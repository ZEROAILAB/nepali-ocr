"""OCR evaluation metrics."""

import unicodedata


def levenshtein_distance(reference, hypothesis):
    """Calculate edit distance over sequences of Unicode code points."""
    if len(reference) < len(hypothesis):
        reference, hypothesis = hypothesis, reference

    previous = list(range(len(hypothesis) + 1))

    for i, ref_char in enumerate(reference, start=1):
        current = [i]

        for j, hyp_char in enumerate(hypothesis, start=1):
            current.append(min(
                current[j - 1] + 1,
                previous[j] + 1,
                previous[j - 1] + (ref_char != hyp_char),
            ))

        previous = current

    return previous[-1]


def character_error_rate(reference, hypothesis, form="NFC"):
    """Calculate CER after Unicode normalization.

    CER = edit distance / reference code-point count.

    Returns 0 when both strings are empty and infinity when only
    the reference is empty.
    """
    if not isinstance(reference, str) or not isinstance(hypothesis, str):
        raise TypeError("reference and hypothesis must be strings")

    if form not in ("NFC", "NFD", "NFKC", "NFKD"):
        raise ValueError("Unsupported Unicode normalization form")

    reference = unicodedata.normalize(form, reference)
    hypothesis = unicodedata.normalize(form, hypothesis)

    errors = levenshtein_distance(reference, hypothesis)

    if not reference:
        return 0.0 if not hypothesis else float("inf")

    return errors / len(reference)


def corpus_cer(pairs, form="NFC"):
    """Calculate aggregate CER over (reference, hypothesis) pairs."""
    total_errors = 0
    total_reference_chars = 0
    total_hypothesis_chars = 0

    for reference, hypothesis in pairs:
        if not isinstance(reference, str) or not isinstance(hypothesis, str):
            raise TypeError("all reference and hypothesis values must be strings")

        if form not in ("NFC", "NFD", "NFKC", "NFKD"):
            raise ValueError("Unsupported Unicode normalization form")

        reference = unicodedata.normalize(form, reference)
        hypothesis = unicodedata.normalize(form, hypothesis)

        total_errors += levenshtein_distance(reference, hypothesis)
        total_reference_chars += len(reference)
        total_hypothesis_chars += len(hypothesis)

    if total_reference_chars == 0:
        return 0.0 if total_hypothesis_chars == 0 else float("inf")

    return total_errors / total_reference_chars
