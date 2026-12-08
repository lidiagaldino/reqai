"""Export the approved B10 blind-key crosswalk after the consolidated gate."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from research.evaluation.assisted_review import (
    EXPERIMENT_ID,
    REVIEW_DIR,
    validate_review_dir,
)

DEFAULT_MAP = Path("research/evaluation/internal") / f"{EXPERIMENT_ID}.blind-map.json"
DEFAULT_OUTPUT = Path("research/results") / f"{EXPERIMENT_ID}-revealed-blind-map.json"


def build_disclosure(mapping: dict[str, Any], approval_sha256: str) -> dict[str, Any]:
    if mapping.get("experiment_id") != EXPERIMENT_ID:
        raise ValueError("blind map belongs to a different experiment")
    responses = mapping.get("responses", [])
    pairs = mapping.get("pairs", [])
    response_ids = [item.get("blind_response_id") for item in responses]
    attempts = [item.get("attempt_id") for item in responses]
    if (
        len(responses) != 11
        or len(set(response_ids)) != 11
        or len(set(attempts)) != 11
        or len(pairs) != 5
    ):
        raise ValueError("blind map must contain 11 unique responses and five pairs")
    response_by_blind_id = {item["blind_response_id"]: item for item in responses}
    pair_ids = [item.get("comparison_id") for item in pairs]
    if len(set(pair_ids)) != 5:
        raise ValueError("blind map has duplicate pair IDs")
    for pair in pairs:
        left = response_by_blind_id.get(pair.get("left_response_id"))
        right = response_by_blind_id.get(pair.get("right_response_id"))
        if left is None or right is None:
            raise ValueError(f"{pair.get('comparison_id')}: pair references unknown response")
        if (
            left["attempt_id"] == right["attempt_id"]
            or left["sample_id"] != right["sample_id"]
            or left["sample_id"] != pair.get("sample_id")
            or left["strategy"] != pair.get("left_strategy")
            or right["strategy"] != pair.get("right_strategy")
            or {left["strategy"], right["strategy"]} != {"ZERO_SHOT", "FEW_SHOT"}
        ):
            raise ValueError(f"{pair.get('comparison_id')}: invalid pair mapping")
    return {
        "schema_version": "b10-revealed-blind-map-v1.0",
        "experiment_id": EXPERIMENT_ID,
        "approval_set_sha256": approval_sha256,
        "responses": [
            {
                "blind_response_id": item["blind_response_id"],
                "attempt_id": item["attempt_id"],
                "sample_id": item["sample_id"],
                "strategy": item["strategy"],
            }
            for item in sorted(responses, key=lambda row: row["blind_response_id"])
        ],
        "pairs": [
            {
                "comparison_id": item["comparison_id"],
                "sample_id": item["sample_id"],
                "left_response_id": item["left_response_id"],
                "left_strategy": item["left_strategy"],
                "right_response_id": item["right_response_id"],
                "right_strategy": item["right_strategy"],
            }
            for item in sorted(pairs, key=lambda row: row["comparison_id"])
        ],
    }


def write_disclosure(
    review_dir: Path = REVIEW_DIR,
    mapping_path: Path = DEFAULT_MAP,
    output_path: Path = DEFAULT_OUTPUT,
) -> Path:
    technical_set, approval, _, _ = validate_review_dir(review_dir)
    if approval.status != "approved" or approval.decision == "pending":
        raise ValueError("human approval is pending; the internal map was not opened")
    review_bytes = (review_dir / "technical-review-set-v2.json").read_bytes()
    review_hash = hashlib.sha256(review_bytes).hexdigest()
    if review_hash != approval.review_set_sha256:
        raise ValueError("approval hash does not match the approved technical review set")
    if technical_set.experiment_id != EXPERIMENT_ID:
        raise ValueError("approved review set belongs to a different experiment")

    # The internal mapping is read only after the approval register and hash validate.
    map_bytes = mapping_path.read_bytes()
    mapping = json.loads(map_bytes)
    disclosure = build_disclosure(mapping, review_hash)
    disclosure["source_map_sha256"] = hashlib.sha256(map_bytes).hexdigest()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(disclosure, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return output_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review-dir", type=Path, default=REVIEW_DIR)
    parser.add_argument("--blind-map", type=Path, default=DEFAULT_MAP)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)
    path = write_disclosure(args.review_dir, args.blind_map, args.output)
    print(json.dumps({"disclosed_mapping": str(path)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
