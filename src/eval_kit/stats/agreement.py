"""Agreement between a judge and a human: Cohen's kappa, i.e. agreement beyond chance."""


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
