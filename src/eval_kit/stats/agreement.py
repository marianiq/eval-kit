"""Agreement between a judge and a human: Cohen's kappa, i.e. agreement beyond chance."""

import random

from eval_kit.stats.bootstrap import _interval


def cohen_kappa(judge: list[bool], human: list[bool]) -> float | None:
    """Agreement between judge and human verdicts, corrected for chance.

    Raw agreement is misleading: when most items are OK, a judge that always
    says OK agrees most of the time without looking. Kappa removes the agreement
    expected by chance: 1 is perfect, 0 is no better than chance, below 0 is worse.

    Args:
        judge: The judge's verdict for each item (True = OK).
        human: The human's verdict for the same items, in the same order.

    Returns:
        Kappa, or None when both always give the same answer (undefined).

    Raises:
        ValueError: if the lists are empty or of different lengths.
    """
    if len(judge) != len(human):
        raise ValueError("judge and human must have the same length")
    if not judge or  not human:
        raise ValueError("judge and human must not be empty.")
    n = len(judge)
    observed = sum(1 for j, h in zip(judge, human) if j == h) / n
    p_judge = sum(judge) / n
    p_human = sum(human) /n 
    expected = p_judge * p_human + (1 - p_judge) * (1 - p_human)
    if expected==1:
        return None 
    return (observed - expected) / (1 - expected)


def kappa_ci(judge: list[bool], human: list[bool], n_resamples: int = 10_000,
             confidence: float = 0.95, seed: int = 0) -> tuple:
    """Cohen's kappa and its bootstrap confidence interval, resampling the labelled items.

    Args:
        judge: The judge's verdict for each item.
        human: The human's verdict for the same items.
        n_resamples: Number of bootstrap resamples.
        confidence: Coverage of the interval.
        seed: Random seed, so the same labels always give the same interval.

    Returns:
        (kappa, low, high), or (None, None, None) when kappa is undefined.
    """
    kappa = cohen_kappa(judge, human)
    if kappa is None:
        return None, None, None                              
    rng = random.Random(seed)
    n = len(judge)
    kappas = []
    for _ in range(n_resamples):
        drawn = rng.choices(range(n), k=n)          
        resampled = cohen_kappa([judge[i] for i in drawn], [human[i] for i in drawn])
        if resampled is not None:
            kappas.append(resampled)
    low, high = _interval(kappas, confidence)
    return kappa, low, high

MIN_KAPPA = 0.6      # the judge agrees well with the human
MIN_LOW = 0.4        # and we are sure it is not a poor judge by luck


def judge_may_block(kappa: float | None, low: float | None) -> bool:
    """Principle P4: may a judge with this kappa block a merge?

    Args:
        kappa: The judge's kappa against human labels.
        low: The lower bound of its 95% confidence interval.

    Returns:
        True only if kappa >= 0.6 and low >= 0.4; False when kappa is undefined.
    """
    if kappa is None or low is None:
        return False
    return kappa >= MIN_KAPPA and low >= MIN_LOW                                             # trou 3
