"""Command-line dataset validator and OCR CER evaluator."""

import argparse
import json
import math
import sys

from .manifest import load_manifest, validate_manifest
from .metrics import corpus_cer


def _load_predictions(path):
    pairs = []

    with open(path, "r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue

            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    "Invalid JSON on line {}".format(line_number)
                ) from exc

            if not isinstance(record, dict):
                raise ValueError("Line {} must be an object".format(line_number))

            reference = record.get("reference")
            hypothesis = record.get("hypothesis")

            if not isinstance(reference, str) or not isinstance(hypothesis, str):
                raise ValueError(
                    "Line {} needs string reference and hypothesis".format(line_number)
                )

            pairs.append((reference, hypothesis))

    if not pairs:
        raise ValueError("Prediction file contains no records")

    return pairs


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Validate Nepali OCR datasets and evaluate OCR predictions."
    )

    commands = parser.add_subparsers(dest="command", required=True)

    validate_parser = commands.add_parser("validate")
    validate_parser.add_argument("manifest")
    validate_parser.add_argument(
        "--dataset-root",
        help="Root folder containing the relative image paths in the manifest",
    )

    score_parser = commands.add_parser("score")
    score_parser.add_argument("predictions")
    score_parser.add_argument("--output")
    score_parser.add_argument(
        "--normalization",
        choices=["NFC", "NFD", "NFKC", "NFKD"],
        default="NFC",
    )

    args = parser.parse_args(argv)

    try:
        if args.command == "validate":
            manifest = load_manifest(args.manifest)
            errors = validate_manifest(
                manifest,
                dataset_root=args.dataset_root,
            )

            report = {
                "valid": not errors,
                "dataset_id": manifest.get("dataset_id")
                    if isinstance(manifest, dict) else None,
                "samples": len(manifest.get("samples", []))
                    if isinstance(manifest, dict)
                    and isinstance(manifest.get("samples"), list)
                    else 0,
                "files_checked": args.dataset_root is not None,
                "errors": errors,
            }

            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 0 if not errors else 1

        pairs = _load_predictions(args.predictions)
        score = corpus_cer(pairs, form=args.normalization)

        report = {
            "samples": len(pairs),
            "corpus_cer": score if math.isfinite(score) else None,
            "protocol": {
                "normalization": args.normalization,
                "unit": "Unicode code points",
                "metric": "Levenshtein edit distance / reference length",
            },
        }

        output = json.dumps(
            report,
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
        )

        if args.output:
            with open(args.output, "w", encoding="utf-8") as stream:
                stream.write(output + "\n")
            print("Report saved to {}".format(args.output))
        else:
            print(output)

        return 0

    except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
        print("Error: {}".format(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
