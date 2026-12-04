#!/usr/bin/env python3
"""Check an approved TrainPilot #494 delivery without uploading or modifying its media."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
PILOT_MANIFEST = ROOT / "docs/design/494/pilot-inputs.json"
CATALOG = ROOT / "app/src/main/resources/native-catalog-main-7473.json"
REVIEW_FIELDS = ("full_clip", "grip_and_support_closeup", "loop_boundary", "equipment_and_identity")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require_coverage(actual, expected, label):
    require(actual == expected,
            f"{label}: missing {sorted(expected - actual)}, unexpected {sorted(actual - expected)}")


def require_text(row, key, label):
    value = row.get(key)
    require(isinstance(value, str) and value.strip(), f"{label}: missing {key}")
    return value


def require_hash(row, key, label):
    digest = require_text(row, key, label)
    require(re.fullmatch(r"[a-f0-9]{64}", digest), f"{label}: invalid {key}")
    return digest


def verify_row(row):
    exercise_id = row["exercise_id"]
    url = urlparse(require_text(row, "reference_url", exercise_id))
    require(url.scheme in ("https", "http") and url.netloc, f"{exercise_id}: invalid reference URL")
    require_text(row, "reference_rights", exercise_id)
    require_text(row, "generation_model", exercise_id)
    inputs = row.get("generation_inputs")
    require(isinstance(inputs, list) and inputs, f"{exercise_id}: missing generation input evidence")
    for item in inputs:
        require_text(item, "source", exercise_id)
        require_hash(item, "sha256", exercise_id)
        require_text(item, "rights_evidence", exercise_id)
    review = row.get("review", {})
    require(review.get("result") == "pass" and all(review.get(key) is True for key in REVIEW_FIELDS),
            f"{exercise_id}: visual review is incomplete")


def verify_media(path, digest, codec, all_hashes):
    with path.open("rb") as media:
        actual = hashlib.file_digest(media, "sha256").hexdigest()
    require(actual == digest, f"{path.name}: SHA-256 mismatch")
    require(actual not in all_hashes, f"{path.name}: duplicate content with {all_hashes.get(actual)}")
    all_hashes[actual] = path.name
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,codec_type,pix_fmt:format=format_name",
         "-of", "json", str(path)], check=True, capture_output=True, text=True,
    )
    data = json.loads(probe.stdout)
    streams = data.get("streams", [])
    require(len(streams) == 1 and streams[0].get("codec_type") == "video"
            and streams[0].get("codec_name") == codec, f"{path.name}: expected exactly one {codec} stream")
    if codec == "h264":
        require("mp4" in data["format"]["format_name"].split(",") and streams[0].get("pix_fmt") == "yuv420p",
                f"{path.name}: expected MP4 and yuv420p")
    subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-abort_on", "empty_output", "-i", str(path), "-f", "null", "-"],
                   check=True, capture_output=True, text=True)


def verify(pack, pilot):
    if pilot:
        expected = {row["exercise_id"] for row in load_json(PILOT_MANIFEST)["exercises"]}
    else:
        expected = {row["raw"]["id"] for row in load_json(CATALOG)["exercises"]}
    rows = load_json(pack / "manifest.json")["exercises"]
    by_id = {row["exercise_id"]: row for row in rows}
    require(len(rows) == len(by_id), "Duplicate exercise ID in manifest")
    require_coverage(by_id.keys(), expected, "Manifest IDs")
    outputs = [("videos", "mp4", "h264", "video_sha256"), ("posters", "webp", "webp", "poster_sha256")]
    for folder, extension, _, _ in outputs:
        require_coverage({path.name for path in (pack / folder).iterdir()},
                         {f"{exercise_id}.{extension}" for exercise_id in expected}, folder)
    all_hashes = {}
    for exercise_id, row in sorted(by_id.items()):
        verify_row(row)
        for folder, extension, codec, hash_key in outputs:
            verify_media(pack / folder / f"{exercise_id}.{extension}",
                         require_hash(row, hash_key, exercise_id), codec, all_hashes)
    return len(expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=Path)
    parser.add_argument("--pilot", action="store_true", help="Require the five #494 pilot IDs")
    args = parser.parse_args()
    try:
        count = verify(args.pack.resolve(), args.pilot)
    except subprocess.CalledProcessError as error:
        print(f"Media verification failed: {error.stderr.strip() or error}", file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Package verification failed: {error}", file=sys.stderr)
        return 1
    print(f"Verified {count} catalog IDs, {count} videos and {count} posters.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
