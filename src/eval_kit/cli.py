"""Command line, driven by eval.toml:
    evalkit init           equip a new project (eval.toml, evaluators, scenarios, CI)
    evalkit dataset push   send scenarios to LangSmith and freeze a tagged version
    evalkit run            run an experiment (the first one becomes the baseline)
    evalkit gate           run the candidate and block it if it regressed
    evalkit calibrate      measure an LLM judge against human labels
    evalkit online score   score production runs with the gate's reference-free evaluators
    evalkit online alert   exit 1 (and post to EVALKIT_ALERT_WEBHOOK) when scores drop

Exit codes: 0 passed, 1 blocked by the gate (the agent regressed),
2 error (the evaluation could not be done: config, baseline, dataset...).
"""

import argparse
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv
from langsmith import Client

from eval_kit.calibration import CalibrationError, calibrate, read_labels
from eval_kit.config import ConfigError, EvalConfig, load_config
from eval_kit.datasets import DatasetError, push
from eval_kit.experiments import RunError, experiment_scores, experiment_usage, run_experiment
from eval_kit.experiments.runner import resolve
from eval_kit.gate import decide
from eval_kit.init import NEXT_STEPS, PROFILES, InitError, init_project
from eval_kit.online import check_drop, latest_scores, notify, score_production

EXIT_PASSED, EXIT_BLOCKED, EXIT_ERROR = 0, 1, 2


def _prepare(config_path: str) -> EvalConfig:
    """Load eval.toml, the project's .env and make the evaluated project importable.

    The .env next to eval.toml provides the API keys on a developer machine. It
    never overrides a variable that is already set, so CI secrets always win.
    Key values are never printed.

    Args:
        config_path: Path to eval.toml; its folder is the project root.

    Returns:
        The validated configuration.
    """
    path = Path(config_path).resolve()
    config = load_config(path)
    load_dotenv(path.parent / ".env", override=False)
    sys.path.insert(0, str(path.parent))
    return config


def cmd_run(args: argparse.Namespace) -> int:
    """Run an experiment and print its name (used to create a first baseline).

    Args:
        args: Parsed command line (args.config).

    Returns:
        EXIT_PASSED once the experiment is recorded.
    """
    config = _prepare(args.config)
    print(f"experiment: {run_experiment(config, Client())}")
    return EXIT_PASSED


def cmd_gate(args: argparse.Namespace) -> int:
    """Run the candidate, compare it to the baseline and print the verdict.

    Args:
        args: Parsed command line (args.config).

    Returns:
        EXIT_PASSED if the gate passes, EXIT_BLOCKED otherwise.

    Raises:
        RunError: if eval.toml has no [baseline] (fail closed).
    """
    config = _prepare(args.config)
    if config.baseline is None:
        raise RunError("eval.toml has no [baseline]: run `evalkit run` once, then put "
                       "the experiment name in [baseline] experiment = \"...\"")

    candidate = run_experiment(config, Client())
    result = decide(config.rules,
                    experiment_scores(config.baseline.experiment),
                    experiment_scores(candidate),
                    repetitions=config.run.repetitions,
                    costs=config.costs,
                    baseline_usage=experiment_usage(config.baseline.experiment),
                    candidate_usage=experiment_usage(candidate))

    for line in result.report:
        print(line)
    if result.passed:
        print("✅ GATE PASSED")
    else:
        print("❌ GATE FAILED")
        for problem in result.problems:
            print(f"  - {problem}")
    return EXIT_PASSED if result.passed else EXIT_BLOCKED


def cmd_calibrate(args: argparse.Namespace) -> int:
    """Run one evaluator on human-labelled items and print its agreement with the human.

    Args:
        args: Parsed command line (args.config, args.evaluator, args.labels).

    Returns:
        EXIT_PASSED once the report is printed.

    Raises:
        RunError: if eval.toml lists no evaluator with that name.
    """
    config = _prepare(args.config)
    evaluators = {e.__name__: e for e in resolve(config.project.evaluators)}
    if args.evaluator not in evaluators:
        raise RunError(f"no evaluator named {args.evaluator!r} in {config.project.evaluators}")
    result = calibrate(evaluators[args.evaluator], read_labels(args.labels))

    print(f"calibration of {args.evaluator} on {result.n} labelled items")
    print(f"  judge OK / human OK : {result.both_ok}      judge KO / human KO : {result.both_ko}")
    print(f"  judge OK / human KO : {result.judge_ok_human_ko}       judge KO / human OK : {result.judge_ko_human_ok}")
    if result.kappa is None:
        print("kappa undefined: every label is the same, the judge cannot be assessed")
    else:
        print(f"kappa {result.kappa:.2f}, 95% CI [{result.low:.2f}; {result.high:.2f}]")
    verdict = "may block" if result.may_block else "may NOT block"
    print(f"verdict: {args.evaluator} {verdict} (P4: kappa >= 0.6 and lower bound >= 0.4)")
    print("disagreements:")
    for d in result.disagreements:
        human, judge = ("OK" if d["human"] else "KO"), ("OK" if d["judge"] else "KO")
        print(f"  {d['id']}  human {human}, judge {judge} : {d['comment']}")
    return EXIT_PASSED

def cmd_init(args: argparse.Namespace) -> int:
    """Write the starter files of a project and print what stays to do.

    Args:
        args: Parsed command line (profile, dataset, owner, dir, force).

    Returns:
        EXIT_PASSED once the files are written.
    """
    for path in init_project(args.dir, args.profile, args.dataset, args.owner, args.force):
        print(f"  wrote {path}")
    if not args.owner:
        print("  (no --owner: no CODEOWNERS; P10 wants eval.toml reviewed, add one later)")
    print(NEXT_STEPS.format(dataset=args.dataset))
    return EXIT_PASSED


def cmd_dataset_push(args: argparse.Namespace) -> int:
    """Send the scenarios file to LangSmith and tag the dataset version.

    Args:
        args: Parsed command line (file, name, tag, split).

    Returns:
        EXIT_PASSED once the version is tagged.
    """
    load_dotenv(Path(".env"), override=False)
    added, total = push(args.file, args.name, args.tag, args.split)
    print(f"{args.name}: {added} example(s) added, {total} in all, version tagged {args.tag!r} "
          f"(split {args.split!r}); put tag = \"{args.tag}\" in eval.toml [dataset]")
    return EXIT_PASSED


def _online(config: EvalConfig):
    """The [online] section and its evaluator functions, or an error."""
    if config.online is None:
        raise RunError("eval.toml has no [online] section: project, evaluators, max_drop...")
    by_name = {e.__name__: e for e in resolve(config.project.evaluators)}
    missing = [name for name in config.online.evaluators if name not in by_name]
    if missing:
        raise RunError(f"[online] evaluators not found in {config.project.evaluators}: {', '.join(missing)}")
    return config.online, [by_name[name] for name in config.online.evaluators]


def cmd_online_score(args: argparse.Namespace) -> int:
    """Score the recent production runs and store the scores in LangSmith.

    Returns:
        EXIT_PASSED once the scores are written.
    """
    online, evaluators = _online(_prepare(args.config))
    since = datetime.now(timezone.utc) - timedelta(hours=online.lookback_hours)
    result = score_production(online.project, evaluators, since, online.sample_rate)
    print(f"{online.project}: {result['runs']} run(s) in the last {online.lookback_hours} h, "
          f"{result['scored']} scored now")
    for key, scores in result["scores"].items():
        print(f"  {key}: {len(scores)} score(s), mean {sum(scores) / len(scores):.0%}")
    for error in result["errors"]:
        print(f"  error (no score written): {error}")
    return EXIT_ERROR if result["errors"] else EXIT_PASSED


def cmd_online_alert(args: argparse.Namespace) -> int:
    """Compare the latest production scores with the ones before; alert on a drop.

    Returns:
        EXIT_BLOCKED (1) when an alert fired, EXIT_PASSED otherwise.
    """
    online, _ = _online(_prepare(args.config))
    fired = []
    for key in online.evaluators:
        recent, reference = latest_scores(online.project, key, online.window, online.reference)
        alert = check_drop(key, recent, reference, online.max_drop, online.min_runs)
        print(alert.message)
        if alert.fired:
            fired.append(alert.message)
    if fired and notify(f"[{online.project}] " + " | ".join(fired)):
        print("alert posted to the webhook")
    return EXIT_BLOCKED if fired else EXIT_PASSED


def build_parser() -> argparse.ArgumentParser:
    """Describe the commands and their options for argparse.

    Returns:
        The parser of the `evalkit` command line.
    """
    parser = argparse.ArgumentParser(prog="evalkit", description="Evaluate an LLM agent with LangSmith.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, func, help_text in [
        ("run", cmd_run, "run an experiment on the frozen dataset"),
        ("gate", cmd_gate, "run the candidate and block it if it regressed"),
    ]:
        command = commands.add_parser(name, help=help_text)
        command.add_argument("--config", default="eval.toml", help="path to eval.toml")
        command.set_defaults(func=func)

    calibrate_cmd = commands.add_parser("calibrate", help="measure an LLM judge against human labels")
    calibrate_cmd.add_argument("--config", default="eval.toml", help="path to eval.toml")
    calibrate_cmd.add_argument("--evaluator", required=True, help="evaluator name, e.g. message_conforme")
    calibrate_cmd.add_argument("--labels", required=True, help="CSV with an OK/KO human column")
    calibrate_cmd.set_defaults(func=cmd_calibrate)

    init_cmd = commands.add_parser("init", help="equip a new project: eval.toml, evaluators, scenarios, CI")
    init_cmd.add_argument("--profile", required=True, choices=PROFILES)
    init_cmd.add_argument("--dataset", required=True, help="LangSmith dataset name")
    init_cmd.add_argument("--owner", help="GitHub user or team reviewing eval.toml, e.g. @marianiq")
    init_cmd.add_argument("--dir", default=".", help="project folder")
    init_cmd.add_argument("--force", action="store_true", help="overwrite existing files")
    init_cmd.set_defaults(func=cmd_init)

    dataset_cmd = commands.add_parser("dataset", help="manage the LangSmith dataset")
    dataset_sub = dataset_cmd.add_subparsers(dest="dataset_command", required=True)
    push_cmd = dataset_sub.add_parser("push", help="send scenarios and freeze a tagged version")
    push_cmd.add_argument("file", help="JSON list of {inputs, outputs}")
    push_cmd.add_argument("--name", required=True, help="LangSmith dataset name")
    push_cmd.add_argument("--tag", required=True, help="version tag, e.g. v1")
    push_cmd.add_argument("--split", default="holdout")
    push_cmd.set_defaults(func=cmd_dataset_push)

    online_cmd = commands.add_parser("online", help="production: score real traffic, alert on a drop")
    online_sub = online_cmd.add_subparsers(dest="online_command", required=True)
    for name, func, help_text in [
        ("score", cmd_online_score, "score recent production runs with the [online] evaluators"),
        ("alert", cmd_online_alert, "exit 1 when the latest scores dropped beyond max_drop"),
    ]:
        command = online_sub.add_parser(name, help=help_text)
        command.add_argument("--config", default="eval.toml", help="path to eval.toml")
        command.set_defaults(func=func)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point of the `evalkit` command.

    Args:
        argv: Arguments without the program name; None reads the real command line.

    Returns:
        The exit code: 0 passed, 1 blocked, 2 error.
    """
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ConfigError, RunError, CalibrationError, InitError, DatasetError) as e:
        print(f"error: {e}", file=sys.stderr)
        return EXIT_ERROR
