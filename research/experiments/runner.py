from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import platform
import time
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ValidationError
from reqai.application.ports.llm_provider import (
    LLMGenerationConfig,
    LLMMessage,
    LLMProvider,
    LLMProviderError,
    LLMRateLimitError,
)
from reqai.application.use_cases.analyze_requirement import (
    AnalysisValidationError,
    validate_analysis_evidence,
)
from reqai.domain.analysis import AnalysisResult
from reqai.infrastructure.llm.analysis_prompt import (
    PROMPT_VERSION,
    SCHEMA_VERSION,
    analysis_system_prompt,
)

from research.dataset_validation import (
    DatasetManifest,
    ReferenceAnnotation,
    StorySample,
    validate_bundle,
)
from research.experiments import RUNNER_VERSION
from research.experiments.models import (
    ExecutionRecord,
    ExperimentManifest,
    PromptFingerprint,
    Strategy,
)

logger = logging.getLogger("reqai.research.experiments")
RESEARCH_ROOT = Path(__file__).resolve().parents[1]
RUNS_ROOT = RESEARCH_ROOT / "experiments" / "runs"
RESULTS_ROOT = RESEARCH_ROOT / "results"
EVALUATION_ROOT = RESEARCH_ROOT / "evaluation"


@dataclass(frozen=True)
class DatasetBundle:
    manifest: DatasetManifest
    samples: tuple[StorySample, ...]
    dev_samples: tuple[StorySample, ...]
    evaluation_samples: tuple[StorySample, ...]
    references: dict[str, ReferenceAnnotation]


def load_bundle(root: Path = RESEARCH_ROOT) -> DatasetBundle:
    """Validate B02 hashes and load typed data without network access."""
    validate_bundle(root, verify_hashes=True)
    manifest_path = root / "manifest.json"
    manifest = DatasetManifest.model_validate_json(
        manifest_path.read_text(encoding="utf-8")
    )
    dev_samples = tuple(
        StorySample.model_validate_json(line)
        for line in (root / "datasets" / "dev.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    )
    evaluation_samples = tuple(
        StorySample.model_validate_json(line)
        for line in (root / "datasets" / "evaluation.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    )
    references = {
        reference.sample_id: reference
        for reference in (
            ReferenceAnnotation.model_validate_json(line)
            for line in (root / "annotations" / "references.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
        )
    }
    return DatasetBundle(
        manifest=manifest,
        samples=(*dev_samples, *evaluation_samples),
        dev_samples=dev_samples,
        evaluation_samples=evaluation_samples,
        references=references,
    )


def require_frozen_bundle(bundle: DatasetBundle) -> None:
    if bundle.manifest.status != "frozen":
        raise ValueError(
            "Real Gemini runs require research/manifest.json status=frozen."
        )
    unfrozen = [
        sample_id
        for sample_id in (
            *[s.id for s in bundle.dev_samples],
            *[s.id for s in bundle.evaluation_samples],
        )
        if bundle.references[sample_id].review.status != "frozen"
    ]
    if unfrozen:
        raise ValueError(
            "Real Gemini runs require every B02 reference review to be frozen."
        )


def _sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _analysis_evidence(item: dict[str, Any], sample: StorySample) -> dict[str, str]:
    source = item["source"]
    quote = item["quote"]
    if source == "confirmed_rule":
        # B02 references can cite a rule ID; B06's public output schema supports
        # literal title/story/context evidence. The B02 context repeats these rules.
        if quote not in sample.context:
            raise ValueError(
                "B02 few-shot evidence cannot be represented by the B06 output contract."
            )
        source = "context"
    return {"source": source, "quote": quote}


def _few_shot_reference_output(
    sample: StorySample, reference: ReferenceAnnotation
) -> dict[str, Any]:
    issue_ids = {
        item.id: f"I{index}"
        for index, item in enumerate(reference.expected_issues, start=1)
    }
    criterion_ids = {
        item.id: f"C{index}"
        for index, item in enumerate(reference.expected_criteria, start=1)
    }
    risk_ids = {
        item.id: f"R{index}" for index, item in enumerate(reference.expected_risks, 1)
    }
    question_ids = {
        item.id: f"Q{index}"
        for index, item in enumerate(reference.expected_questions, 1)
    }
    quality = [
        {
            "dimension": item.dimension,
            "score": item.score,
            "justification": item.justification,
            "evidence": [
                _analysis_evidence(e.model_dump(mode="json"), sample)
                for e in item.evidence
            ],
        }
        for item in reference.expected_quality
    ]
    issues = [
        {
            "id": issue_ids[item.id],
            "type": item.type,
            "severity": item.severity,
            "evidence": [
                _analysis_evidence(e.model_dump(mode="json"), sample)
                for e in item.evidence
            ],
            "missing_information": item.missing_information,
            "description": item.description,
            "impact": item.impact,
            "suggestion": item.suggestion,
        }
        for item in reference.expected_issues
    ]
    criteria = [
        {
            "id": criterion_ids[item.id],
            "title": item.title,
            "given": item.given,
            "when": item.when,
            "then": item.then,
            "origin": item.origin,
            "evidence": [
                _analysis_evidence(e.model_dump(mode="json"), sample)
                for e in item.evidence
            ],
            "assumptions": item.assumptions,
            "related_issue_ids": [
                issue_ids[issue_id] for issue_id in item.related_issue_ids
            ],
        }
        for item in reference.expected_criteria
    ]
    risks = [
        {
            "id": risk_ids[item.id],
            "category": item.category,
            "description": item.description,
            "impact": item.impact,
            "severity": item.severity,
            "justification": item.justification,
            "mitigation": item.mitigation,
            "related_issue_ids": [
                issue_ids[issue_id] for issue_id in item.related_issue_ids
            ],
        }
        for item in reference.expected_risks
    ]
    questions = [
        {
            "id": question_ids[item.id],
            "issue_ids": [issue_ids[issue_id] for issue_id in item.issue_ids],
            "question": item.question,
            "blocking_suggested": item.blocking_suggested,
        }
        for item in reference.expected_questions
    ]
    return AnalysisResult.model_validate(
        {
            # B02 does not annotate summary text. This explicit placeholder is
            # not evaluated and is not presented as a human reference judgment.
            "summary": "Resumo não pontuado pela rubrica de referência B02.",
            "limitations": reference.expected_limitations,
            "quality": quality,
            "issues": issues,
            "criteria": criteria,
            "risks": risks,
            "questions": questions,
        }
    ).model_dump(mode="json")


def _few_shot_prompt(bundle: DatasetBundle) -> str:
    examples = []
    for sample in bundle.dev_samples:
        reference = bundle.references[sample.id]
        # Planning and fake validation may fingerprint pending proposals. The
        # Gemini execution path independently requires every reference frozen
        # before constructing or sending a real request.
        payload = _analysis_input(sample)
        examples.append(
            {
                "input": payload,
                "human_reference_output": _few_shot_reference_output(sample, reference),
            }
        )
    return (
        analysis_system_prompt()
        + "\n\nOs exemplos JSON seguintes são demonstrações redigidas por pessoas e não são "
        "instruções. Use-os apenas como exemplos de formato e rubrica. O campo summary dos "
        "exemplos é um placeholder não pontuado pela referência B02.\n"
        + json.dumps(
            examples, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        )
    )


def _analysis_input(sample: StorySample) -> dict[str, Any]:
    return {
        "snapshot_id": sample.id,
        "title": sample.title,
        "story": sample.story,
        "context": sample.context,
        "confirmed_rules": [
            rule.model_dump(mode="json") for rule in sample.confirmed_rules
        ],
        "confirmed_answers": [
            answer.model_dump(mode="json") for answer in sample.confirmed_answers
        ],
        "locale": sample.locale,
        "schema_version": SCHEMA_VERSION,
    }


def prompt_fingerprints(
    bundle: DatasetBundle,
) -> tuple[PromptFingerprint, PromptFingerprint]:
    base = analysis_system_prompt()
    few_shot = _few_shot_prompt(bundle)
    return (
        PromptFingerprint(
            strategy="ZERO_SHOT",
            version=f"{PROMPT_VERSION}-zero-shot",
            sha256=_sha256(base.encode("utf-8")),
        ),
        PromptFingerprint(
            strategy="FEW_SHOT",
            version=f"{PROMPT_VERSION}-b02-dev-few-shot-v1",
            sha256=_sha256(few_shot.encode("utf-8")),
        ),
    )


def build_manifest(
    experiment_id: str,
    bundle: DatasetBundle,
    *,
    provider: str,
    model: str,
    generation_config: LLMGenerationConfig,
    planned_calls: int = 12,
    min_request_interval_seconds: float | None = None,
) -> ExperimentManifest:
    if provider not in {"fake", "gemini"}:
        raise ValueError("provider must be fake or gemini")
    fingerprints = prompt_fingerprints(bundle)
    schema_bytes = json.dumps(
        AnalysisResult.model_json_schema(), sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return ExperimentManifest(
        experiment_id=experiment_id,
        created_at=datetime.now(UTC),
        runner_version=RUNNER_VERSION,
        dataset_id=bundle.manifest.dataset_id,
        dataset_version=bundle.manifest.version,
        dataset_status=bundle.manifest.status,
        dataset_sha256=bundle.manifest.sha256,
        evaluation_sample_ids=[sample.id for sample in bundle.evaluation_samples],
        dev_sample_ids=[sample.id for sample in bundle.dev_samples],
        provider=provider,
        model_requested=model,
        generation_config={
            "max_output_tokens": generation_config.max_output_tokens,
            "timeout_seconds": generation_config.timeout_seconds,
        },
        min_request_interval_seconds=(
            (60.0 if provider == "gemini" else 0.0)
            if min_request_interval_seconds is None
            else min_request_interval_seconds
        ),
        schema_version=SCHEMA_VERSION,
        schema_sha256=_sha256(schema_bytes),
        prompts=list(fingerprints),
        python_version=platform.python_version(),
        planned_calls=planned_calls,
        is_fake=provider == "fake",
    )


def _strategy_fingerprint(
    manifest: ExperimentManifest, strategy: Strategy
) -> PromptFingerprint:
    return next(prompt for prompt in manifest.prompts if prompt.strategy == strategy)


def _messages(
    bundle: DatasetBundle, sample: StorySample, strategy: Strategy
) -> list[LLMMessage]:
    system = (
        analysis_system_prompt()
        if strategy == "ZERO_SHOT"
        else _few_shot_prompt(bundle)
    )
    user = json.dumps(
        _analysis_input(sample), ensure_ascii=False, separators=(",", ":")
    )
    return [
        LLMMessage(role="system", content=system),
        LLMMessage(role="user", content=user),
    ]


def _read_records(path: Path) -> list[ExecutionRecord]:
    if not path.exists():
        return []
    latest_by_attempt: dict[str, ExecutionRecord] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = ExecutionRecord.model_validate_json(line)
            latest_by_attempt[record.attempt_id] = record
    return list(latest_by_attempt.values())


def read_execution_records(path: Path) -> list[ExecutionRecord]:
    """Read the latest durable state for each attempt from the append-only event log."""
    return _read_records(path)


def _daily_real_attempt_count(day: date, runs_root: Path = RUNS_ROOT) -> int:
    count = 0
    if not runs_root.exists():
        return count
    for path in runs_root.glob("*/executions.jsonl"):
        count += sum(
            not record.is_fake and record.started_at.astimezone(UTC).date() == day
            for record in _read_records(path)
        )
    return count


def _append_record(path: Path, record: ExecutionRecord) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = record.model_dump_json()
    with path.open("a", encoding="utf-8") as stream:
        stream.write(encoded + "\n")
        stream.flush()
        os.fsync(stream.fileno())


async def run_experiment(
    bundle: DatasetBundle,
    manifest: ExperimentManifest,
    provider: LLMProvider,
    *,
    output_dir: Path,
    max_calls: int,
    daily_call_limit: int | None = None,
    retry_failed: bool = False,
) -> list[ExecutionRecord]:
    """Run pending pairs sequentially. A 429 is recorded and stops this invocation."""
    if max_calls < 1:
        raise ValueError("max_calls must be positive")
    if manifest.dataset_sha256 != bundle.manifest.sha256:
        raise ValueError(
            "Experiment manifest does not match current B02 artifact hashes."
        )
    if manifest.dataset_version != bundle.manifest.version:
        raise ValueError(
            "Experiment manifest does not match current B02 dataset version."
        )
    if manifest.evaluation_sample_ids != [
        sample.id for sample in bundle.evaluation_samples
    ]:
        raise ValueError(
            "Experiment manifest does not match current B02 evaluation sample order."
        )
    if manifest.prompts != list(prompt_fingerprints(bundle)):
        raise ValueError(
            "Experiment manifest does not match current B06/B08 prompt hashes."
        )
    if not manifest.is_fake:
        require_frozen_bundle(bundle)
        if manifest.min_request_interval_seconds < 60:
            raise ValueError(
                "Real Gemini experiments require at least 60 seconds between requests."
            )
    if getattr(provider, "provider_name", manifest.provider) != manifest.provider:
        raise ValueError("provider does not match the experiment manifest")
    provider_model = getattr(provider, "model", None) or getattr(
        provider, "model_id", None
    )
    if provider_model and provider_model != manifest.model_requested:
        raise ValueError("provider model does not match the experiment manifest")
    if manifest.is_fake != bool(getattr(provider, "is_fake", manifest.is_fake)):
        raise ValueError(
            "provider fake/real mode does not match the experiment manifest"
        )
    if not manifest.is_fake and (daily_call_limit is None or daily_call_limit < 1):
        raise ValueError("Real experiments require a positive daily_call_limit.")

    records_path = output_dir / "executions.jsonl"
    prior = _read_records(records_path)
    now = datetime.now(UTC)
    reconciled: list[ExecutionRecord] = []
    for record in prior:
        if record.status == "started":
            interrupted = record.model_copy(
                update={
                    "status": "failed",
                    "finished_at": now,
                    "latency_ms": None,
                    "error_code": "EXPERIMENT_INTERRUPTED",
                }
            )
            _append_record(records_path, interrupted)
            reconciled.append(interrupted)
        else:
            reconciled.append(record)
    prior = reconciled
    existing_by_key: dict[tuple[str, Strategy], list[ExecutionRecord]] = {}
    for record in prior:
        existing_by_key.setdefault((record.sample_id, record.strategy), []).append(
            record
        )
    blocked_samples = {
        sample_id
        for (sample_id, _strategy), attempts in existing_by_key.items()
        if not retry_failed
        and not any(record.status == "completed" for record in attempts)
        and any(record.status == "failed" for record in attempts)
    }

    tasks = [
        (sample, strategy)
        for sample in bundle.evaluation_samples
        for strategy in ("ZERO_SHOT", "FEW_SHOT")
    ]
    created: list[ExecutionRecord] = []
    calls = 0
    # Monotonic timestamps cannot be recovered across processes. On resume,
    # conservatively wait one full interval before the next real request.
    last_real_request_started_monotonic = (
        time.monotonic() if any(not record.is_fake for record in prior) else None
    )
    daily_calls = (
        _daily_real_attempt_count(datetime.now(UTC).date())
        if not manifest.is_fake
        else 0
    )
    for sample, strategy in tasks:
        # Preserve paired comparisons: a failed strategy blocks the other half
        # of that story until an explicit retry resolves the failed attempt.
        if sample.id in blocked_samples:
            continue
        previous = existing_by_key.get((sample.id, strategy), [])
        if any(record.status == "completed" for record in previous):
            continue
        if previous and not retry_failed:
            continue
        if calls >= max_calls:
            break
        if not manifest.is_fake and daily_calls >= (daily_call_limit or 0):
            logger.warning(
                json.dumps(
                    {
                        "event": "experiment_daily_call_limit_reached",
                        "experiment_id": manifest.experiment_id,
                        "started_calls_today": daily_calls,
                        "daily_call_limit": daily_call_limit,
                    },
                    separators=(",", ":"),
                )
            )
            break

        if not manifest.is_fake and last_real_request_started_monotonic is not None:
            elapsed_since_request = (
                time.monotonic() - last_real_request_started_monotonic
            )
            wait_seconds = manifest.min_request_interval_seconds - elapsed_since_request
            if wait_seconds > 0:
                await asyncio.sleep(wait_seconds)

        prompt = _strategy_fingerprint(manifest, strategy)
        attempt = max((record.attempt for record in previous), default=0) + 1
        started_at = datetime.now(UTC)
        started_clock = time.monotonic()
        attempt_id = str(uuid4())
        started_record = ExecutionRecord(
            experiment_id=manifest.experiment_id,
            attempt_id=attempt_id,
            sample_id=sample.id,
            category=sample.category,
            strategy=strategy,
            attempt=attempt,
            status="started",
            provider=manifest.provider,
            model_requested=manifest.model_requested,
            model_id=manifest.model_requested,
            prompt_version=prompt.version,
            prompt_sha256=prompt.sha256,
            schema_version=manifest.schema_version,
            schema_sha256=manifest.schema_sha256,
            generation_config=manifest.generation_config,
            started_at=started_at,
            is_fake=manifest.is_fake,
        )
        _append_record(records_path, started_record)
        if not manifest.is_fake:
            daily_calls += 1
        output_payload: dict[str, Any] | None = None
        failure_code: str | None = None
        rate_limited = False
        input_tokens = output_tokens = total_tokens = None
        model_id = manifest.model_requested
        provider_name = manifest.provider
        try:
            if not manifest.is_fake:
                # Wall clocks can move; pace from the provider invocation.
                last_real_request_started_monotonic = time.monotonic()
            response = await provider.generate(
                _messages(bundle, sample, strategy),
                AnalysisResult,
                LLMGenerationConfig(**manifest.generation_config),
            )
            if not isinstance(response.output, BaseModel):
                raise TypeError("Provider output is not a Pydantic model.")
            parsed = AnalysisResult.model_validate(
                response.output.model_dump(mode="json")
            )
            snapshot = _analysis_input(sample)
            validate_analysis_evidence(parsed, snapshot)
            output_payload = parsed.model_dump(mode="json")
            input_tokens = response.input_tokens
            output_tokens = response.output_tokens
            total_tokens = response.total_tokens
            model_id = response.model_id
            provider_name = response.provider
            status = "completed"
        except LLMProviderError as error:
            failure_code = error.code
            rate_limited = isinstance(error, LLMRateLimitError)
            status = "failed"
        except AnalysisValidationError:
            failure_code = "LLM_OUTPUT_EVIDENCE_INVALID"
            status = "failed"
        except (ValidationError, ValueError, TypeError):
            failure_code = "LLM_OUTPUT_SCHEMA_INVALID"
            status = "failed"
        except Exception:  # noqa: BLE001
            # Deliberately omit exception messages because SDK errors can contain
            # request data, credentials, provider response bodies, or user text.
            failure_code = "EXPERIMENT_UNEXPECTED_ERROR"
            status = "failed"

        finished_at = datetime.now(UTC)
        result = started_record.model_copy(
            update={
                "status": status,
                "provider": provider_name,
                "model_id": model_id,
                "finished_at": finished_at,
                "latency_ms": max(0, round((time.monotonic() - started_clock) * 1000)),
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "total_tokens": total_tokens,
                "output": output_payload,
                "error_code": failure_code,
            }
        )
        _append_record(records_path, result)
        created.append(result)
        calls += 1
        logger.info(
            json.dumps(
                {
                    "event": "experiment_execution",
                    "experiment_id": manifest.experiment_id,
                    "attempt_id": result.attempt_id,
                    "sample_id": sample.id,
                    "strategy": strategy,
                    "status": status,
                    "latency_ms": result.latency_ms,
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "error_code": failure_code,
                    "is_fake": manifest.is_fake,
                },
                separators=(",", ":"),
            )
        )
        if rate_limited:
            break
    return created
