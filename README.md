<div align="center">

  <img src="https://raw.githubusercontent.com/ZEROAILAB/ZEROAILAB/main/zero-ai-lab.svg" alt="ZERO AI Lab" width="320"/>

  <h1>Nepali OCR</h1>
  <p><strong>Dataset validation and evaluation utilities for Nepali OCR research.</strong></p>
  <p>
    <a href="https://github.com/ZEROAILAB"><img src="https://img.shields.io/badge/ZERO%20AI%20LAB-RESEARCH-0E7490?style=for-the-badge" alt="ZERO AI Lab"/></a>
    <img src="https://img.shields.io/badge/category-OCR%20Research-334155?style=for-the-badge" alt="OCR Research"/>
    <img src="https://img.shields.io/badge/status-early%20development-64748B?style=for-the-badge" alt="early development"/>
  </p>
  <p><a href="https://github.com/ZEROAILAB">Organization</a> · <a href="https://github.com/ZEROAILAB/nepali-ocr">Repository</a></p>

</div>

---

<div align="center">

  <img src="https://raw.githubusercontent.com/ZEROAILAB/ZEROAILAB/main/zero-ai-lab.svg" alt="ZERO AI Lab" width="320"/>

  <h1>Nepali OCR</h1>
  <p><strong>Dataset validation and evaluation utilities for Nepali OCR research.</strong></p>
  <p>
    <a href="https://github.com/ZEROAILAB"><img src="https://img.shields.io/badge/ZERO%20AI%20LAB-RESEARCH-0E7490?style=for-the-badge" alt="ZERO AI Lab"/></a>
    <img src="https://img.shields.io/badge/category-OCR%20Research-334155?style=for-the-badge" alt="OCR Research"/>
    <img src="https://img.shields.io/badge/status-early%20development-64748B?style=for-the-badge" alt="early development"/>
  </p>
  <p><a href="https://github.com/ZEROAILAB">Organization</a> · <a href="https://github.com/ZEROAILAB/nepali-ocr">Repository</a></p>

</div>

---

Dataset validation and evaluation utilities for Nepali OCR research.

**Version:** 0.1.0  
**Status:** Early development  
**Maintained by:** ZERO AI Lab

This repository provides infrastructure for documenting, checking and evaluating OCR datasets. It is not a trained OCR recognition model.

## Features

- OCR dataset manifest validation
- Image path and file existence checks
- Duplicate sample and cross-split image detection
- Dataset rights, consent and privacy metadata
- Character Error Rate (CER)
- JSONL prediction scoring
- Python API and command-line interface

## Installation

    git clone https://github.com/ZEROAILAB/nepali-ocr.git
    cd nepali-ocr
    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -e .

## Validate a manifest

    nepali-ocr validate examples/manifest.template.json

To also verify image files and detect identical images across splits:

    nepali-ocr validate manifest.json --dataset-root ./dataset

Image paths must be relative to the dataset root.

## OCR evaluation

Create a JSONL file with one reference and prediction per line:

    {"id":"page-001","reference":"नेपाल सरकार","hypothesis":"नेपाल सरकार"}
    {"id":"page-002","reference":"नमस्ते संसार","hypothesis":"नमस्ते ससार"}

Run:

    nepali-ocr score examples/cer-smoke-test.jsonl

Save a JSON report:

    nepali-ocr score examples/cer-smoke-test.jsonl --output cer-report.json

## Python API

    from nepali_ocr import character_error_rate, validate_manifest

    print(character_error_rate("नेपाल सरकार", "नेपाल सरकर"))

## Metric definition

CER is Levenshtein edit distance over Unicode code points divided by the reference code-point count after Unicode normalization.

NFC is the default normalization form. CER is not grapheme-cluster-aware in this release.

If both strings are empty, CER is zero. If only the reference is empty, CER is infinity in the Python API and `null` in JSON output.

## Dataset manifest

See [examples/manifest.template.json](examples/manifest.template.json).

Every sample records:

- Image path and transcription
- Train, validation or test split
- Source reference
- Rights status
- Consent status
- Personal-data presence
- Privacy-review status

Dataset rights and privacy metadata must be documented before a sample is released. Unknown or restricted rights and unresolved consent fail validation.

## Important limitations

See the [OCR evaluation protocol](docs/evaluation-protocol.md) for metric interpretation, dataset split controls, and rights boundaries.

- This project does not recognize text from images.
- File validation checks paths, extensions, existence and duplicate content; it does not decode or visually inspect images.
- Metadata validation does not establish that copyright claims or consent records are legally sufficient.
- The template contains no actual OCR samples.
- Demo predictions are synthetic examples, not benchmark results.

## Tests

    python -m unittest discover -s tests -v

## Contributing

Submit code with tests and datasets with source attribution, licence documentation and appropriate privacy review. Do not contribute private documents or identifiable personal data without appropriate rights and safeguards.

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT License. See [LICENSE](LICENSE).
