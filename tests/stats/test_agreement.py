"""Tests of judge/human agreement: Cohen's kappa, i.e. agreement beyond chance."""

import pytest

from eval_kit.stats import cohen_kappa, judge_may_block, kappa_ci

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



# ── how sure are we of a kappa? bootstrap over the labelled items ──────────

JUDGE_20 = [T] * 12 + [F] * 5 + [T] * 2 + [F] * 1
HUMAN_20 = [T] * 12 + [F] * 5 + [F] * 2 + [T] * 1


def test_interval_surrounds_the_kappa():
    kappa, low, high = kappa_ci(JUDGE_20, HUMAN_20)
    assert kappa == pytest.approx(0.659, abs=0.001)
    assert low <= kappa <= high


def test_same_seed_gives_the_same_interval():
    assert kappa_ci(JUDGE_20, HUMAN_20, seed=3) == kappa_ci(JUDGE_20, HUMAN_20, seed=3)


def test_more_labels_give_a_narrower_interval():
    _, low_20, high_20 = kappa_ci(JUDGE_20, HUMAN_20)
    _, low_80, high_80 = kappa_ci(JUDGE_20 * 4, HUMAN_20 * 4)
    assert high_80 - low_80 < high_20 - low_20


def test_perfect_judge_has_a_perfect_interval():
    assert kappa_ci([T, F] * 10, [T, F] * 10) == (1.0, 1.0, 1.0)


def test_undefined_kappa_gives_no_interval():
    assert kappa_ci([T] * 5, [T] * 5) == (None, None, None)


# ── principle P4: may this judge block a merge? ────────────────────────────

def test_solid_and_proven_judge_may_block():
    assert judge_may_block(0.70, 0.50)


def test_good_kappa_but_too_uncertain_may_not_block():
    # Kappa 0.66 on 20 labels: the interval goes down to 0.23, not proven.
    assert not judge_may_block(0.66, 0.23)


def test_weak_judge_may_not_block():
    assert not judge_may_block(0.50, 0.45)


def test_undefined_kappa_may_not_block():
    assert not judge_may_block(None, None)


def test_twenty_labels_are_not_enough_for_this_judge():
    kappa, low, _ = kappa_ci(JUDGE_20, HUMAN_20)
    assert not judge_may_block(kappa, low)
    kappa, low, _ = kappa_ci(JUDGE_20 * 4, HUMAN_20 * 4)   # same judge, 80 labels
    assert judge_may_block(kappa, low)
