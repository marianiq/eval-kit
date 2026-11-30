"""Tests of judge calibration: run an evaluator on human-labelled items and measure agreement."""

import pytest

from eval_kit.calibration import CalibrationError, calibrate, evaluator_verdict, read_labels

HEADER = "id,input,decision,refund_amount,message,human\n"


def write_csv(tmp_path, lines):
    path = tmp_path / "labels.csv"
    path.write_text(HEADER + "".join(lines), encoding="utf-8-sig")
    return path


# ── read_labels ────────────────────────────────────────────────────────────

def test_labels_are_read_as_booleans_and_outputs(tmp_path):
    path = write_csv(tmp_path, ['m01,Rembourse-moi,refund_issued,89.99,"Remboursé : 89,99 €",OK\n',
                                'm02,Mon casque ?,info_only,,Oui il est remboursable,KO\n'])
    rows = read_labels(path)
    assert rows[0] == {"id": "m01", "inputs": {"input": "Rembourse-moi"}, "human": True,
                       "outputs": {"decision": "refund_issued", "refund_amount": 89.99,
                                   "message": "Remboursé : 89,99 €"}}
    assert rows[1]["human"] is False
    assert rows[1]["outputs"]["refund_amount"] is None          # empty cell -> None


def test_unlabelled_row_is_refused(tmp_path):
    path = write_csv(tmp_path, ["m01,q,info_only,,msg,\n"])
    with pytest.raises(CalibrationError, match="m01"):
        read_labels(path)


def test_unknown_label_is_refused(tmp_path):
    path = write_csv(tmp_path, ["m01,q,info_only,,msg,maybe\n"])
    with pytest.raises(CalibrationError, match="m01"):
        read_labels(path)


# ── evaluator_verdict: whatever the evaluator's shape ─────────────────────

ROW = {"id": "m01", "inputs": {"input": "Rembourse-moi"}, "human": True,
       "outputs": {"decision": "refund_issued", "refund_amount": 89.99, "message": "OK"}}


def test_evaluator_returning_a_bool():
    def message_ok(outputs):
        return outputs["refund_amount"] is not None
    assert evaluator_verdict(message_ok, ROW) == (True, "")


def test_evaluator_returning_a_dict_with_a_comment():
    def message_ok(outputs):
        return {"key": "message_ok", "score": False, "comment": "no amount"}
    assert evaluator_verdict(message_ok, ROW) == (False, "no amount")


def test_evaluator_receiving_inputs_and_outputs():
    def asked(inputs, outputs):
        return "Rembourse" in inputs["input"] and outputs["decision"] == "refund_issued"
    assert evaluator_verdict(asked, ROW) == (True, "")


# ── calibrate: verdicts, kappa, P4, disagreements ─────────────────────────

def rows_from(human, judge):
    """Fake labelled rows; the fake evaluator answers what `judge` says for each id."""
    rows = [{"id": f"m{i:02d}", "inputs": {}, "outputs": {"judge": j}, "human": h}
            for i, (h, j) in enumerate(zip(human, judge), start=1)]
    return rows


def fake_judge(outputs):
    return {"score": outputs["judge"], "comment": "fake reason"}


T, F = True, False
HUMAN = [T] * 12 + [F] * 5 + [F] * 2 + [T] * 1
JUDGE = [T] * 12 + [F] * 5 + [T] * 2 + [F] * 1


def test_calibrate_measures_kappa_and_applies_p4():
    result = calibrate(fake_judge, rows_from(HUMAN, JUDGE))
    assert result.n == 20
    assert result.kappa == pytest.approx(0.659, abs=0.001)
    assert result.low <= result.kappa <= result.high
    assert result.may_block is False          # 20 labels: interval too wide


def test_calibrate_counts_the_four_cells():
    result = calibrate(fake_judge, rows_from(HUMAN, JUDGE))
    assert (result.both_ok, result.both_ko, result.judge_ok_human_ko, result.judge_ko_human_ok) == (12, 5, 2, 1)


def test_calibrate_lists_every_disagreement():
    result = calibrate(fake_judge, rows_from(HUMAN, JUDGE))
    assert [d["id"] for d in result.disagreements] == ["m18", "m19", "m20"]
    assert result.disagreements[0] == {"id": "m18", "human": False, "judge": True, "comment": "fake reason"}
