# OCR dataset and evaluation protocol

This repository provides manifest validation and character-error-rate utilities. It does not contain a Nepali OCR recognition model or an official evaluation corpus.

```mermaid
flowchart LR
  M[Dataset manifest] --> P[Metadata and rights checks]
  P --> F[Optional image-root checks]
  F --> H[Existence, safe path, content hashes]
  H --> S[Documented train / validation / test split]
  S --> O[OCR predictions + references]
  O --> N[Unicode normalization]
  N --> E[Edit distance / reference code points]
```

## Character error rate

The implementation normalizes reference and hypothesis using NFC by default and computes Levenshtein distance over Unicode code points:

\[
\mathrm{CER}=\frac{S+D+I}{N_{ref}},
\]

where (S,D,I) are substitution, deletion, and insertion counts under a minimum edit alignment, and (N_{ref}) is the reference code-point count. This implementation does not segment grapheme clusters, ignore punctuation, or normalize whitespace beyond the selected Unicode normalization. Empty references return 0 when the hypothesis is also empty, otherwise infinity.

Corpus CER aggregates edit counts and reference lengths across pairs before division. Document the exact reference transcription policy, split, preprocessing, and whether images were deduplicated across splits. A metric implementation cannot validate transcription correctness.

## Manifest checks and rights

The manifest validator can check schema fields, source URL, license status fields, safe relative image paths, optional file existence, and duplicate file content across splits. It does not decode images, judge transcription quality, prove copyright ownership, or determine that consent is legally sufficient. Rights, consent, and privacy fields must be resolved by responsible data stewards before a dataset is released.

## Reproducibility record

For model evaluation, record model/version, inference parameters, software versions, hardware, image preprocessing, dataset manifest hash, split, reference policy, normalization, and output hashes. Keep training data separate from evaluation data and disclose any known overlap or tuning on the test set.
