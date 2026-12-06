import json
import os
import tempfile
import unittest

from nepali_ocr import (
    load_manifest,
    validate_manifest,
    character_error_rate,
    corpus_cer,
)
from nepali_ocr.cli import main


def sample_record():
    return {
        "id": "page-001",
        "image": "images/page-001.png",
        "transcription": "नेपाल सरकार",
        "split": "train",
        "source_reference": "https://example.org/source/page-001",
        "rights_status": "documented",
        "consent_status": "not-required",
        "contains_personal_data": False,
        "privacy_reviewed": True,
    }


def valid_manifest():
    return {
        "schema_version": "1.0",
        "dataset_id": "nepali-document-demo",
        "title": "Nepali document test set",
        "description": "A test manifest.",
        "language": "Nepali",
        "script": "Devanagari",
        "publisher": "Example Publisher",
        "source_url": "https://example.org/dataset",
        "license": {
            "name": "Example licence",
            "status": "publisher-stated",
            "url": "https://example.org/licence",
            "redistribution_allowed": True,
        },
        "samples": [sample_record()],
    }


class TestOCRMetrics(unittest.TestCase):

    def test_identical_text(self):
        self.assertEqual(character_error_rate("नेपाल", "नेपाल"), 0.0)

    def test_character_error_rate(self):
        self.assertAlmostEqual(character_error_rate("नेपाल", "नेपल"), 0.2)

    def test_unicode_nfc_normalization(self):
        self.assertEqual(
            character_error_rate("é", "e\u0301"),
            0.0,
        )

    def test_empty_strings(self):
        self.assertEqual(character_error_rate("", ""), 0.0)

    def test_empty_reference(self):
        self.assertEqual(character_error_rate("", "नेपाल"), float("inf"))

    def test_rejects_non_string(self):
        with self.assertRaises(TypeError):
            character_error_rate(123, "नेपाल")

    def test_corpus_cer(self):
        score = corpus_cer([
            ("नेपाल", "नेपाल"),
            ("सरकार", "सरकर"),
        ])
        self.assertAlmostEqual(score, 1 / 10)

    def test_empty_corpus(self):
        self.assertEqual(corpus_cer([]), 0.0)


class TestManifestValidation(unittest.TestCase):

    def test_valid_manifest(self):
        self.assertEqual(validate_manifest(valid_manifest()), [])

    def test_rejects_non_object(self):
        self.assertTrue(validate_manifest([]))

    def test_rejects_bad_schema_version(self):
        data = valid_manifest()
        data["schema_version"] = "2.0"
        self.assertTrue(validate_manifest(data))

    def test_rejects_invalid_source_url(self):
        data = valid_manifest()
        data["source_url"] = "not-a-url"
        self.assertTrue(validate_manifest(data))

    def test_rejects_unknown_license_status(self):
        data = valid_manifest()
        data["license"]["status"] = "unknown"
        self.assertTrue(validate_manifest(data))

    def test_rejects_undocumented_rights(self):
        data = valid_manifest()
        data["samples"][0]["rights_status"] = "unknown"
        self.assertTrue(validate_manifest(data))

    def test_rejects_unknown_consent(self):
        data = valid_manifest()
        data["samples"][0]["consent_status"] = "unknown"
        self.assertTrue(validate_manifest(data))

    def test_requires_privacy_review(self):
        data = valid_manifest()
        data["samples"][0]["contains_personal_data"] = True
        data["samples"][0]["privacy_reviewed"] = False
        self.assertTrue(validate_manifest(data))

    def test_rejects_path_traversal(self):
        data = valid_manifest()
        data["samples"][0]["image"] = "../../secret.png"
        self.assertTrue(validate_manifest(data))

    def test_rejects_unsupported_image_extension(self):
        data = valid_manifest()
        data["samples"][0]["image"] = "images/page.txt"
        self.assertTrue(validate_manifest(data))

    def test_rejects_duplicate_sample_ids(self):
        data = valid_manifest()
        duplicate = sample_record()
        duplicate["image"] = "images/page-002.png"
        data["samples"].append(duplicate)
        self.assertTrue(validate_manifest(data))

    def test_rejects_duplicate_image_paths(self):
        data = valid_manifest()
        duplicate = sample_record()
        duplicate["id"] = "page-002"
        data["samples"].append(duplicate)
        self.assertTrue(validate_manifest(data))

    def test_rejects_invalid_split(self):
        data = valid_manifest()
        data["samples"][0]["split"] = "development"
        self.assertTrue(validate_manifest(data))

    def test_rejects_missing_image_file(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertTrue(
                validate_manifest(valid_manifest(), dataset_root=root)
            )

    def test_rejects_duplicate_image_content_across_splits(self):
        with tempfile.TemporaryDirectory() as root:
            os.mkdir(os.path.join(root, "images"))

            for name in ("page-001.png", "page-002.png"):
                with open(
                    os.path.join(root, "images", name), "wb"
                ) as stream:
                    stream.write(b"same-image-content")

            data = valid_manifest()
            duplicate = sample_record()
            duplicate["id"] = "page-002"
            duplicate["image"] = "images/page-002.png"
            duplicate["split"] = "test"
            data["samples"].append(duplicate)

            errors = validate_manifest(data, dataset_root=root)
            self.assertTrue(any("identical image content" in e for e in errors))

    def test_load_manifest(self):
        data = valid_manifest()

        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", suffix=".json", delete=False
        ) as stream:
            json.dump(data, stream)
            path = stream.name

        try:
            self.assertEqual(load_manifest(path), data)
        finally:
            os.unlink(path)


class TestCLI(unittest.TestCase):

    def test_score_command(self):
        content = (
            '{"reference":"नेपाल","hypothesis":"नेपाल"}\n'
            '{"reference":"सरकार","hypothesis":"सरकर"}\n'
        )

        with tempfile.TemporaryDirectory() as directory:
            input_path = os.path.join(directory, "predictions.jsonl")
            output_path = os.path.join(directory, "report.json")

            with open(input_path, "w", encoding="utf-8") as stream:
                stream.write(content)

            result = main(["score", input_path, "--output", output_path])
            self.assertEqual(result, 0)

            with open(output_path, "r", encoding="utf-8") as stream:
                report = json.load(stream)

            self.assertEqual(report["samples"], 2)
            self.assertGreater(report["corpus_cer"], 0)

    def test_rejects_empty_predictions(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "empty.jsonl")
            with open(path, "w", encoding="utf-8"):
                pass

            self.assertEqual(main(["score", path]), 2)


if __name__ == "__main__":
    unittest.main()
