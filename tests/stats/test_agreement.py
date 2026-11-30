"""Tests of judge/human agreement: Cohen's kappa, i.e. agreement beyond chance."""

import pytest

from eval_kit.stats import cohen_kappa

T, F = True, False


def test_perfect_agreement_is_1():
    assert cohen_kappa([T, T, F, F], [T, T, F, F]) == 1.0


def test_lazy_judge_that_always_says_ok_is_0():
    # 90% raw agreement looks great, but the judge never looked: kappa says so.
    human = [T] * 18 + [F] * 2
    judge = [T] * 20
    assert cohen_kappa(judge, human) == pytest.approx(0.0)


def test_systematic_disagreement_is_negative():
    assert cohen_kappa([T, F], [F, T]) == pytest.approx(-1.0)


def test_realistic_judge():
    # 20 messages: both OK 12, both KO 5, judge OK / human KO 2, judge KO / human OK 1.
    judge = [T] * 12 + [F] * 5 + [T] * 2 + [F] * 1
    human = [T] * 12 + [F] * 5 + [F] * 2 + [T] * 1
    # observed 17/20 = 0.85; expected by chance 0.70*0.65 + 0.30*0.35 = 0.56
    # kappa = (0.85 - 0.56) / (1 - 0.56) = 0.659...
    assert cohen_kappa(judge, human) == pytest.approx(0.659, abs=0.001)


def test_kappa_is_undefined_when_both_never_change_their_answer():
    # Everyone says OK every time: agreement says nothing about the judge.
    assert cohen_kappa([T, T, T], [T, T, T]) is None


def test_lists_of_different_lengths_are_refused():
    with pytest.raises(ValueError):
        cohen_kappa([T, F], [T])


def test_empty_lists_are_refused():
    with pytest.raises(ValueError):
        cohen_kappa([], [])
