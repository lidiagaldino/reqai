import hashlib
import json
from typing import Any


class DeterministicFakeProvider:
    provider_name = "fake"
    model_id = "deterministic-fake-v1"

    def generate(self, snapshot: dict[str, Any]) -> dict[str, Any]:
        canonical = json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        input_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        return {
            "provider": self.provider_name,
            "model_id": self.model_id,
            "is_fake": True,
            "input_hash": input_hash,
            "summary": "Deterministic development response; not an AI analysis.",
        }

