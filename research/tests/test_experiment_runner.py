from __future__ import annotations

import asyncio
import json
from dataclasses import replace
from pathlib import Path

import pytest
from pydantic import BaseModel
from reqai.application.ports.llm_provider import (
    LLMGenerationConfig,
    LLMMessage,
    LLMRateLimitError,
)
from reqai.domain.analysis import (
    AnalysisEvidence,
    AnalysisSeverity,
    IssueType,
    RequirementIssue,
)
from reqai.infrastructure.llm.structured_fake_provider import (
    DeterministicAnalysisProvider,
)

from research.experiments import cli as experiment_cli_module
from research.experiments import runner as experiment_runner_module
from research.experiments.cli import main as experiment_cli
from research.experiments.models import ExecutionRecord, ExperimentManifest
from research.experiments.runner import (
    build_manifest,
    load_bundle,
    read_execution_records,
    run_experiment,
)


class RecordingFakeProvider:
    provider_name = "fake"
    model_id = "recording-fake-v1"
    is_fake = True

    def __init__(self, *, rate_limit_first: bool = False) -> None:
        self.calls: list[list[LLMMessage]] = []
        self.rate_limit_first = rate_limit_first

    async def generate(
        self, messages, schema: type[BaseModel], config: LLMGenerationConfig
    ):
        self.calls.append(messages)
        if self.rate_limit_first and len(self.calls) == 1:
            raise LLMRateLimitError()
        response = await DeterministicAnalysisProvider().generate(
            messages, schema, config
        )
        return response.model_copy(
            update={"requested_model": self.model_id, "model_id": self.model_id}
        )

    async def aclose(self) -> None:
        return None


def _manifest(bundle, *, planned_calls: int = 12) -> ExperimentManifest:
    return build_manifest(
        "test-b08-run",
        bundle,
        provider="fake",
        model="recording-fake-v1",
        generation_config=LLMGenerationConfig(
            max_output_tokens=2000, timeout_seconds=60
        ),
        planned_calls=planned_calls,
    )


def test_run_uses_two_prompt_strategies_with_same_contract_and_fake_provider(
    tmp_path: Path,
) -> None:
    bundle = load_bundle()
    provider = RecordingFakeProvider()
    rows = asyncio.run(
        run_experiment(
            bundle, _manifest(bundle), provider, output_dir=tmp_path, max_calls=2
        )
    )

    assert len(rows) == 2
    assert [row.strategy for row in rows] == ["ZERO_SHOT", "FEW_SHOT"]
    assert all(row.is_fake and row.status == "completed" for row in rows)
    assert rows[0].sample_id == rows[1].sample_id
    assert rows[0].model_id == rows[1].model_id == "recording-fake-v1"
    assert provider.calls[0][0].content != provider.calls[1][0].content
    assert "human_reference_output" in provider.calls[1][0].content
    assert "B02-EVAL-" not in provider.calls[1][0].content
    persisted = read_execution_records(tmp_path / "executions.jsonl")
    assert len(persisted[0].output["quality"]) == 5


def test_resume_skips_completed_pairs_and_continues_with_next_pair(
    tmp_path: Path,
) -> None:
    bundle = load_bundle()
    provider = RecordingFakeProvider()
    manifest = _manifest(bundle)
    first = asyncio.run(
        run_experiment(bundle, manifest, provider, output_dir=tmp_path, max_calls=2)
    )
    second = asyncio.run(
        run_experiment(bundle, manifest, provider, output_dir=tmp_path, max_calls=2)
    )

    assert [row.sample_id for row in first] == [bundle.evaluation_samples[0].id] * 2
    assert [row.sample_id for row in second] == [bundle.evaluation_samples[1].id] * 2
    assert all(row.attempt == 1 for row in [*first, *second])
    assert len((tmp_path / "executions.jsonl").read_text().splitlines()) == 8


def test_rate_limit_is_recorded_and_stops_without_implicit_retry(
    tmp_path: Path,
) -> None:
    bundle = load_bundle()
    provider = RecordingFakeProvider(rate_limit_first=True)
    manifest = _manifest(bundle)
    first = asyncio.run(
        run_experiment(bundle, manifest, provider, output_dir=tmp_path, max_calls=4)
    )
    assert len(first) == 1
    assert first[0].status == "failed"
    assert first[0].error_code == "LLM_RATE_LIMITED"
    assert provider.calls[0][0].content

    skipped = asyncio.run(
        run_experiment(bundle, manifest, provider, output_dir=tmp_path, max_calls=4)
    )
    assert len(skipped) == 4
    assert all(row.sample_id != bundle.evaluation_samples[0].id for row in skipped)
    assert [row.sample_id for row in skipped] == [
        bundle.evaluation_samples[1].id,
        bundle.evaluation_samples[1].id,
        bundle.evaluation_samples[2].id,
        bundle.evaluation_samples[2].id,
    ]
    assert len(provider.calls) == 5


def test_failed_attempt_retries_only_when_explicit_and_is_append_only(
    tmp_path: Path,
) -> None:
    bundle = load_bundle()
    provider = RecordingFakeProvider(rate_limit_first=True)
    manifest = _manifest(bundle)
    first = asyncio.run(
        run_experiment(bundle, manifest, provider, output_dir=tmp_path, max_calls=1)
    )
    retry = asyncio.run(
        run_experiment(
            bundle,
            manifest,
            provider,
            output_dir=tmp_path,
            max_calls=1,
            retry_failed=True,
        )
    )

    assert first[0].attempt == 1
    assert retry[0].attempt == 2
    assert retry[0].status == "completed"
    assert len((tmp_path / "executions.jsonl").read_text().splitlines()) == 4


def test_interrupted_attempt_is_reconciled_and_requires_explicit_retry(
    tmp_path: Path,
) -> None:
    from datetime import UTC, datetime

    from research.experiments.models import ExecutionRecord
    from research.experiments.runner import _append_record, read_execution_records

    bundle = load_bundle()
    manifest = _manifest(bundle)
    sample = bundle.evaluation_samples[0]
    prompt = manifest.prompts[0]
    started = ExecutionRecord(
        experiment_id=manifest.experiment_id,
        attempt_id="interrupted-attempt",
        sample_id=sample.id,
        category=sample.category,
        strategy="ZERO_SHOT",
        attempt=1,
        status="started",
        provider="fake",
        model_requested=manifest.model_requested,
        model_id=manifest.model_requested,
        prompt_version=prompt.version,
        prompt_sha256=prompt.sha256,
        schema_version=manifest.schema_version,
        schema_sha256=manifest.schema_sha256,
        generation_config=manifest.generation_config,
        started_at=datetime.now(UTC),
        is_fake=True,
    )
    _append_record(tmp_path / "executions.jsonl", started)
    provider = RecordingFakeProvider()

    recovered = asyncio.run(
        run_experiment(bundle, manifest, provider, output_dir=tmp_path, max_calls=2)
    )
    interrupted = next(
        row
        for row in read_execution_records(tmp_path / "executions.jsonl")
        if row.attempt_id == started.attempt_id
    )
    assert interrupted.status == "failed"
    assert interrupted.error_code == "EXPERIMENT_INTERRUPTED"
    assert all(row.sample_id != sample.id for row in recovered)

    retried = asyncio.run(
        run_experiment(
            bundle,
            manifest,
            provider,
            output_dir=tmp_path,
            max_calls=2,
            retry_failed=True,
        )
    )
    assert [row.strategy for row in retried] == ["ZERO_SHOT", "FEW_SHOT"]
    assert retried[0].attempt == 2


def test_unexpected_exception_is_sanitized(tmp_path: Path) -> None:
    class BrokenFake(RecordingFakeProvider):
        async def generate(self, messages, schema, config):
            raise RuntimeError("secret-key and prompt content must not be persisted")

    bundle = load_bundle()
    rows = asyncio.run(
        run_experiment(
            bundle, _manifest(bundle), BrokenFake(), output_dir=tmp_path, max_calls=1
        )
    )
    serialized = (tmp_path / "executions.jsonl").read_text()
    assert rows[0].error_code == "EXPERIMENT_UNEXPECTED_ERROR"
    assert "secret-key" not in serialized
    assert "prompt content" not in serialized


def test_literal_evidence_failure_uses_the_b06_sanitized_error_code(
    tmp_path: Path,
) -> None:
    class InvalidEvidenceFake(RecordingFakeProvider):
        async def generate(self, messages, schema, config):
            response = await DeterministicAnalysisProvider().generate(
                messages, schema, config
            )
            issue = RequirementIssue(
                id="I1",
                type=IssueType.VAGUENESS,
                severity=AnalysisSeverity.MEDIUM,
                evidence=[AnalysisEvidence(source="story", quote="not in the story")],
                description="Descrição de teste.",
                impact="Impacto de teste.",
                suggestion="Sugestão de teste.",
            )
            output = response.output.model_copy(update={"issues": [issue]})
            return response.model_copy(update={"output": output})

    bundle = load_bundle()
    rows = asyncio.run(
        run_experiment(
            bundle,
            _manifest(bundle),
            InvalidEvidenceFake(),
            output_dir=tmp_path,
            max_calls=1,
        )
    )

    assert rows[0].error_code == "LLM_OUTPUT_EVIDENCE_INVALID"
    assert rows[0].output is None


def test_invalid_dataset_hashes_fail_before_provider_call(tmp_path: Path) -> None:
    bundle = load_bundle()
    provider = RecordingFakeProvider()
    bad_manifest = _manifest(bundle).model_copy(
        update={"dataset_sha256": {"bad": "hash"}}
    )
    with pytest.raises(ValueError, match="artifact hashes"):
        asyncio.run(
            run_experiment(
                bundle, bad_manifest, provider, output_dir=tmp_path, max_calls=1
            )
        )
    assert not provider.calls


def test_daily_call_counter_counts_each_real_attempt_once_and_excludes_fake(
    tmp_path: Path,
) -> None:
    from datetime import UTC, datetime

    from research.experiments.runner import _append_record, _daily_real_attempt_count

    bundle = load_bundle()
    real = _manifest(bundle).model_copy(
        update={
            "provider": "gemini",
            "is_fake": False,
            "model_requested": "gemini-test",
        }
    )
    sample = bundle.evaluation_samples[0]
    prompt = real.prompts[0]
    common = {
        "experiment_id": real.experiment_id,
        "attempt_id": "real-attempt",
        "sample_id": sample.id,
        "category": sample.category,
        "strategy": "ZERO_SHOT",
        "attempt": 1,
        "provider": "gemini",
        "model_requested": "gemini-test",
        "model_id": "gemini-test",
        "prompt_version": prompt.version,
        "prompt_sha256": prompt.sha256,
        "schema_version": real.schema_version,
        "schema_sha256": real.schema_sha256,
        "generation_config": real.generation_config,
        "started_at": datetime.now(UTC),
        "is_fake": False,
    }
    started = ExecutionRecord(status="started", **common)
    failed = started.model_copy(
        update={
            "status": "failed",
            "finished_at": datetime.now(UTC),
            "error_code": "LLM_RATE_LIMITED",
        }
    )
    fake_started = started.model_copy(
        update={"attempt_id": "fake-attempt", "is_fake": True}
    )
    run_dir = tmp_path / "runs" / real.experiment_id
    log_path = run_dir / "executions.jsonl"
    _append_record(log_path, started)
    _append_record(log_path, failed)
    _append_record(log_path, fake_started)

    assert _daily_real_attempt_count(datetime.now(UTC).date(), tmp_path / "runs") == 1


def test_plan_lists_paired_design_without_producing_results(capsys) -> None:
    result = experiment_cli(["plan"])
    plan = json.loads(capsys.readouterr().out)

    assert result == 0
    assert plan["evaluation_count"] == 6
    assert plan["dev_count"] == 2
    assert plan["planned_calls"] == 12
    assert len(plan["comparisons"]) == 12
    assert [row["strategy"] for row in plan["comparisons"][:2]] == [
        "ZERO_SHOT",
        "FEW_SHOT",
    ]
    assert plan["inference_performed"] is False
    assert plan["real_execution_ready"] is True


def test_cli_fake_run_and_resume_write_only_under_configured_run_root(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    runs_root = tmp_path / "runs"
    monkeypatch.setattr(experiment_cli_module, "RUNS_ROOT", runs_root)

    first_status = experiment_cli(
        [
            "run",
            "--experiment-id",
            "fake-cli-001",
            "--provider",
            "fake",
            "--max-calls",
            "2",
        ]
    )
    first = json.loads(capsys.readouterr().out)
    second_status = experiment_cli(
        ["resume", "--experiment-id", "fake-cli-001", "--max-calls", "2"]
    )
    second = json.loads(capsys.readouterr().out)

    assert first_status == second_status == 0
    assert first["new_attempts"] == second["new_attempts"] == 2
    assert first["is_fake"] is True
    assert second["results_file"] == str(
        runs_root / "fake-cli-001" / "executions.jsonl"
    )
    assert (
        len((runs_root / "fake-cli-001" / "executions.jsonl").read_text().splitlines())
        == 8
    )


def test_cli_closes_provider_on_the_same_event_loop(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    class LoopAwareFakeProvider(RecordingFakeProvider):
        def __init__(self) -> None:
            super().__init__()
            self.generate_loop_id: int | None = None
            self.close_loop_id: int | None = None
            self.close_count = 0

        async def generate(self, messages, schema, config):
            self.generate_loop_id = id(asyncio.get_running_loop())
            return await super().generate(messages, schema, config)

        async def aclose(self) -> None:
            self.close_loop_id = id(asyncio.get_running_loop())
            self.close_count += 1

    runs_root = tmp_path / "runs"
    provider = LoopAwareFakeProvider()
    monkeypatch.setattr(experiment_cli_module, "RUNS_ROOT", runs_root)
    monkeypatch.setattr(
        experiment_cli_module,
        "_provider",
        lambda _name: (
            provider,
            "recording-fake-v1",
            experiment_cli_module.get_settings(),
        ),
    )
    monkeypatch.setattr(
        experiment_cli_module,
        "_configured_model",
        lambda _name, _settings: "recording-fake-v1",
    )

    status = experiment_cli(
        [
            "run",
            "--experiment-id",
            "same-loop-close",
            "--provider",
            "fake",
            "--max-calls",
            "2",
        ]
    )
    capsys.readouterr()

    assert status == 0
    assert provider.generate_loop_id is not None
    assert provider.generate_loop_id == provider.close_loop_id
    assert provider.close_count == 1


def test_cli_closes_provider_on_the_same_loop_when_lock_acquisition_fails(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    class LoopAwareFakeProvider(RecordingFakeProvider):
        def __init__(self) -> None:
            super().__init__()
            self.close_loop_id: int | None = None
            self.close_count = 0

        async def aclose(self) -> None:
            self.close_loop_id = id(asyncio.get_running_loop())
            self.close_count += 1

    class RejectLock:
        def __enter__(self):
            raise ValueError("test lock rejected")

        def __exit__(self, exc_type, exc, traceback):
            return False

    provider = LoopAwareFakeProvider()
    monkeypatch.setattr(experiment_cli_module, "RUNS_ROOT", tmp_path / "runs")
    monkeypatch.setattr(
        experiment_cli_module,
        "_provider",
        lambda _name: (
            provider,
            "recording-fake-v1",
            experiment_cli_module.get_settings(),
        ),
    )
    monkeypatch.setattr(
        experiment_cli_module,
        "_configured_model",
        lambda _name, _settings: "recording-fake-v1",
    )
    monkeypatch.setattr(
        experiment_cli_module, "_daily_gemini_lock", lambda _enabled: RejectLock()
    )

    status = experiment_cli(
        [
            "run",
            "--experiment-id",
            "close-after-lock-error",
            "--provider",
            "fake",
            "--max-calls",
            "2",
        ]
    )
    capsys.readouterr()

    assert status == 2
    assert provider.calls == []
    assert provider.close_loop_id is not None
    assert provider.close_count == 1


def test_real_provider_is_blocked_when_manifest_is_not_frozen(tmp_path: Path) -> None:
    class NoCallGemini:
        provider_name = "gemini"
        is_fake = False

        async def generate(self, messages, schema, config):
            raise AssertionError("no Gemini request may be sent from this test")

    frozen_bundle = load_bundle()
    bundle = replace(
        frozen_bundle,
        manifest=frozen_bundle.manifest.model_copy(
            update={"status": "pending_human_review"}
        ),
    )
    manifest = build_manifest(
        "blocked-real-run",
        bundle,
        provider="gemini",
        model="gemini-3.5-flash-lite",
        generation_config=LLMGenerationConfig(
            max_output_tokens=2000, timeout_seconds=60
        ),
    )
    with pytest.raises(ValueError, match="status=frozen"):
        asyncio.run(
            run_experiment(
                bundle,
                manifest,
                NoCallGemini(),
                output_dir=tmp_path,
                max_calls=12,
                daily_call_limit=12,
            )
        )
    assert not (tmp_path / "executions.jsonl").exists()


def test_real_requests_are_spaced_by_at_least_one_minute(
    tmp_path: Path, monkeypatch
) -> None:
    class RecordingGeminiProvider(RecordingFakeProvider):
        provider_name = "gemini"
        model_id = "gemini-3.5-flash-lite"
        is_fake = False

        async def generate(self, messages, schema, config):
            self.calls.append(messages)
            response = await DeterministicAnalysisProvider().generate(
                messages, schema, config
            )
            return response.model_copy(
                update={
                    "provider": "gemini",
                    "requested_model": self.model_id,
                    "model_id": self.model_id,
                }
            )

    delays: list[float] = []

    async def record_sleep(delay: float) -> None:
        delays.append(delay)

    monkeypatch.setattr(experiment_runner_module.asyncio, "sleep", record_sleep)
    bundle = load_bundle()
    manifest = build_manifest(
        "rate-spaced-gemini-test",
        bundle,
        provider="gemini",
        model="gemini-3.5-flash-lite",
        generation_config=LLMGenerationConfig(
            max_output_tokens=2000, timeout_seconds=60
        ),
    )
    provider = RecordingGeminiProvider()
    records = asyncio.run(
        run_experiment(
            bundle,
            manifest,
            provider,
            output_dir=tmp_path,
            max_calls=2,
            daily_call_limit=12,
        )
    )

    assert manifest.min_request_interval_seconds == 60
    assert len(records) == 2
    assert len(provider.calls) == 2
    assert len(delays) == 1
    assert delays[0] >= 59.9
