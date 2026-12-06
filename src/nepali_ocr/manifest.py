"""OCR dataset manifest validation and provenance checks."""

import hashlib
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
from urllib.parse import urlparse


SCHEMA_VERSION = "1.0"

VALID_SPLITS = {"train", "validation", "test"}

VALID_LICENSE_STATUSES = {
    "publisher-stated",
    "not-stated",
    "restricted",
    "custom",
    "public-domain",
}

VALID_RIGHTS_STATUSES = {
    "documented",
    "restricted",
    "unknown",
}

VALID_CONSENT_STATUSES = {
    "documented",
    "not-required",
    "unknown",
}

IMAGE_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp"
}


def _valid_url(value):
    if not isinstance(value, str):
        return False

    parsed = urlparse(value)
    return (
        parsed.scheme in ("http", "https")
        and bool(parsed.netloc)
        and "." in parsed.netloc
    )


def load_manifest(path):
    """Load an OCR dataset manifest from UTF-8 JSON."""
    with open(path, "r", encoding="utf-8") as stream:
        return json.load(stream)


def _safe_image_path(value):
    """Accept only safe relative image paths."""
    if not isinstance(value, str) or not value.strip():
        return None

    normalized = value.replace("\\", "/")
    posix_path = PurePosixPath(normalized)
    windows_path = PureWindowsPath(normalized)

    if posix_path.is_absolute() or windows_path.is_absolute():
        return None

    if windows_path.drive or ".." in posix_path.parts:
        return None

    if not posix_path.parts:
        return None

    if Path(normalized).suffix.lower() not in IMAGE_EXTENSIONS:
        return None

    return posix_path


def validate_manifest(manifest, dataset_root=None):
    """Return manifest errors.

    When dataset_root is supplied, also verify image existence,
    safe resolution beneath the root, and duplicate image content
    across dataset splits.

    This validates metadata and file references, not image decoding,
    annotation correctness, copyright ownership, or legal consent.
    """
    errors = []

    if not isinstance(manifest, dict):
        return ["Manifest must be a JSON object"]

    required_fields = (
        "schema_version",
        "dataset_id",
        "title",
        "description",
        "language",
        "script",
        "publisher",
        "source_url",
    )

    if manifest.get("schema_version") != SCHEMA_VERSION:
        errors.append("schema_version must be {}".format(SCHEMA_VERSION))

    for field in required_fields:
        value = manifest.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append("{} must be a non-empty string".format(field))

    if not _valid_url(manifest.get("source_url")):
        errors.append("source_url must be a valid HTTP(S) URL")

    license_info = manifest.get("license")

    if not isinstance(license_info, dict):
        errors.append("license must be an object")
    else:
        if not isinstance(license_info.get("name"), str) or not license_info["name"].strip():
            errors.append("license.name must be a non-empty string")

        status = license_info.get("status")
        if status not in VALID_LICENSE_STATUSES:
            errors.append("license.status is not supported")

        redistribution = license_info.get("redistribution_allowed")
        if not isinstance(redistribution, bool):
            errors.append("license.redistribution_allowed must be boolean")

        if status in ("not-stated", "restricted") and redistribution is True:
            errors.append("unstated or restricted licence cannot allow redistribution")

        license_url = license_info.get("url")
        if license_url is not None and not _valid_url(license_url):
            errors.append("license.url must be a valid HTTP(S) URL or null")

    samples = manifest.get("samples")

    if not isinstance(samples, list):
        errors.append("samples must be an array")
        return errors

    seen_ids = set()
    seen_paths = {}
    seen_hashes = {}

    root = Path(dataset_root).resolve() if dataset_root is not None else None

    for index, sample in enumerate(samples):
        prefix = "samples[{}]".format(index)

        if not isinstance(sample, dict):
            errors.append("{} must be an object".format(prefix))
            continue

        for field in ("id", "image", "transcription", "source_reference"):
            value = sample.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append(
                    "{}.{} must be a non-empty string".format(prefix, field)
                )

        sample_id = sample.get("id")
        if isinstance(sample_id, str) and sample_id:
            if sample_id in seen_ids:
                errors.append("{}: duplicate sample id {}".format(prefix, sample_id))
            seen_ids.add(sample_id)

        split = sample.get("split")
        if split not in VALID_SPLITS:
            errors.append(
                "{}.split must be train, validation or test".format(prefix)
            )

        rights = sample.get("rights_status")
        if rights not in VALID_RIGHTS_STATUSES:
            errors.append("{} has an invalid rights_status".format(prefix))
        elif rights != "documented":
            errors.append(
                "{}: sample rights must be documented before release".format(prefix)
            )

        consent = sample.get("consent_status")
        if consent not in VALID_CONSENT_STATUSES:
            errors.append("{} has an invalid consent_status".format(prefix))
        elif consent == "unknown":
            errors.append(
                "{}: consent status must be resolved before release".format(prefix)
            )

        personal_data = sample.get("contains_personal_data")
        privacy_reviewed = sample.get("privacy_reviewed")

        if not isinstance(personal_data, bool):
            errors.append(
                "{}.contains_personal_data must be boolean".format(prefix)
            )

        if not isinstance(privacy_reviewed, bool):
            errors.append(
                "{}.privacy_reviewed must be boolean".format(prefix)
            )
        elif personal_data is True and privacy_reviewed is not True:
            errors.append(
                "{}: personal data requires documented privacy review".format(prefix)
            )

        image_path = _safe_image_path(sample.get("image"))

        if image_path is None:
            errors.append(
                "{}.image must be a safe relative image path with a supported extension".format(
                    prefix
                )
            )
            continue

        normalized_path = image_path.as_posix().casefold()

        if normalized_path in seen_paths:
            errors.append(
                "{}: image path is duplicated from {}".format(
                    prefix, seen_paths[normalized_path]
                )
            )
        else:
            seen_paths[normalized_path] = prefix

        if root is not None:
            candidate = (root / Path(*image_path.parts)).resolve()

            try:
                candidate.relative_to(root)
            except ValueError:
                errors.append("{}: image path escapes dataset root".format(prefix))
                continue

            if not candidate.is_file():
                errors.append(
                    "{}: image file does not exist: {}".format(prefix, image_path)
                )
                continue

            digest = hashlib.sha256()
            try:
                with candidate.open("rb") as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        digest.update(chunk)
            except OSError as exc:
                errors.append(
                    "{}: cannot read image file: {}".format(prefix, exc)
                )
                continue

            file_hash = digest.hexdigest()

            previous = seen_hashes.get(file_hash)
            if previous is not None and previous != split:
                errors.append(
                    "{}: identical image content appears in {} and {} splits".format(
                        prefix, previous, split
                    )
                )
            else:
                seen_hashes[file_hash] = split

    return errors
