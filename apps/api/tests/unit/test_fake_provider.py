from reqai.infrastructure.llm.fake_provider import DeterministicFakeProvider


def test_fake_provider_is_deterministic_and_explicit() -> None:
    provider = DeterministicFakeProvider()
    snapshot = {"title": "História sintética", "story": "Como pessoa usuária..."}

    first = provider.generate(snapshot)
    second = provider.generate(snapshot)

    assert first == second
    assert first["provider"] == "fake"
    assert first["is_fake"] is True
    assert first["model_id"] == "deterministic-fake-v1"


def test_fake_provider_changes_fingerprint_when_snapshot_changes() -> None:
    provider = DeterministicFakeProvider()

    first = provider.generate({"story": "A"})
    second = provider.generate({"story": "B"})
    assert first["input_hash"] != second["input_hash"]

