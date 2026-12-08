from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from reqai.application.ports.llm_provider import LLMGenerationConfig
from reqai.infrastructure.llm.gemini_provider import GeminiProvider
from reqai.infrastructure.llm.structured_fake_provider import (
    DeterministicAnalysisProvider,
)
from reqai.infrastructure.settings import get_settings

from research.experiments.models import ExperimentManifest
from research.experiments.runner import (
    RUNS_ROOT,
    build_manifest,
    load_bundle,
    prompt_fingerprints,
    require_frozen_bundle,
    run_experiment,
)


def _experiment_id(value: str) -> str:
    if not value or any(
        character
        not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-"
        for character in value
    ):
        raise argparse.ArgumentTypeError(
            "experiment id contains unsupported characters"
        )
    return value


def _manifest_path(experiment_id: str) -> Path:
    return RUNS_ROOT / experiment_id / "manifest.json"


def _load_manifest(experiment_id: str) -> ExperimentManifest:
    path = _manifest_path(experiment_id)
    if not path.is_file():
        raise FileNotFoundError(f"Experiment manifest not found: {path}")
    return ExperimentManifest.model_validate_json(path.read_text(encoding="utf-8"))


def _write_manifest(path: Path, manifest: ExperimentManifest) -> None:
    path.parent.mkdir(parents=True, exist_ok=False)
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(manifest.model_dump_json(indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


@contextmanager
def _daily_gemini_lock(enabled: bool) -> Iterator[None]:
    if not enabled:
        yield
        return
    import fcntl

    RUNS_ROOT.mkdir(parents=True, exist_ok=True)
    lock_path = RUNS_ROOT / ".gemini-daily-limit.lock"
    with lock_path.open("a", encoding="utf-8") as stream:
        try:
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError(
                "Another Gemini experiment is active; retry after it finishes."
            ) from error
        try:
            yield
        finally:
            fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def _provider(provider_name: str):
    settings = get_settings()
    if provider_name == "fake":
        return DeterministicAnalysisProvider(), "deterministic-analysis-v1", settings
    if settings.llm_mode != "gemini":
        raise ValueError("Gemini execution requires LLM_MODE=gemini in apps/api/.env.")
    api_key = (
        settings.gemini_api_key.get_secret_value() if settings.gemini_api_key else ""
    )
    if not api_key:
        raise ValueError("GEMINI_API_KEY is required for a Gemini experiment.")
    return (
        GeminiProvider(api_key=api_key, model=settings.gemini_model),
        settings.gemini_model,
        settings,
    )


def _validate_real_execution(
    bundle,
    *,
    confirm_real: bool,
    max_calls: int,
    settings,
) -> None:
    if not confirm_real:
        raise ValueError("Gemini calls require the explicit --confirm-real flag.")
    require_frozen_bundle(bundle)
    if max_calls <= 0 or max_calls > bundle.manifest.counts.evaluation * 2:
        raise ValueError("max-calls must be between 1 and the 12 planned comparisons.")
    if max_calls % 2:
        raise ValueError(
            "Gemini call budgets must be even so the selected stories stay paired."
        )
    if max_calls > settings.max_calls_per_day:
        raise ValueError("max-calls exceeds MAX_CALLS_PER_DAY configured for the API.")


def _validate_existing_manifest(
    manifest: ExperimentManifest, bundle, model: str, config: LLMGenerationConfig
) -> None:
    current_prompts = prompt_fingerprints(bundle)
    if manifest.dataset_sha256 != bundle.manifest.sha256:
        raise ValueError(
            "Current B02 hashes differ from this experiment; create a new experiment id."
        )
    if manifest.dataset_version != bundle.manifest.version:
        raise ValueError(
            "Current B02 version differs from this experiment; create a new experiment id."
        )
    if manifest.model_requested != model:
        raise ValueError(
            "Model differs from the experiment manifest; create a new experiment id."
        )
    if manifest.generation_config != {
        "max_output_tokens": config.max_output_tokens,
        "timeout_seconds": config.timeout_seconds,
    }:
        raise ValueError("Generation parameters differ from the experiment manifest.")
    if manifest.prompts != list(current_prompts):
        raise ValueError(
            "Prompt hashes differ from the experiment manifest; create a new experiment id."
        )


async def _run_and_close_provider(
    bundle,
    manifest: ExperimentManifest,
    provider,
    *,
    output_dir: Path,
    max_calls: int,
    daily_call_limit: int,
    retry_failed: bool,
    lock_enabled: bool,
):
    try:
        with _daily_gemini_lock(lock_enabled):
            return await run_experiment(
                bundle,
                manifest,
                provider,
                output_dir=output_dir,
                max_calls=max_calls,
                daily_call_limit=daily_call_limit,
                retry_failed=retry_failed,
            )
    finally:
        await provider.aclose()


def _configured_model(provider_name: str, settings) -> str:
    if provider_name == "fake":
        return "deterministic-analysis-v1"
    if settings.llm_mode != "gemini":
        raise ValueError("Gemini execution requires LLM_MODE=gemini in apps/api/.env.")
    if not settings.gemini_api_key or not settings.gemini_api_key.get_secret_value():
        raise ValueError("GEMINI_API_KEY is required for a Gemini experiment.")
    return settings.gemini_model


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Executor de experimentos ReqAI (B08)."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser(
        "plan", help="valida e lista as 12 combinações sem inferência"
    )
    run_parser = subparsers.add_parser("run", help="cria e executa um experimento")
    run_parser.add_argument("--experiment-id", required=True, type=_experiment_id)
    run_parser.add_argument("--provider", choices=("fake", "gemini"), default="fake")
    run_parser.add_argument("--max-calls", required=True, type=int)
    run_parser.add_argument("--confirm-real", action="store_true")
    resume_parser = subparsers.add_parser(
        "resume", help="retoma combinações ainda sem execução"
    )
    resume_parser.add_argument("--experiment-id", required=True, type=_experiment_id)
    resume_parser.add_argument("--max-calls", required=True, type=int)
    resume_parser.add_argument("--confirm-real", action="store_true")
    resume_parser.add_argument("--retry-failed", action="store_true")
    args = parser.parse_args(argv)

    try:
        bundle = load_bundle()
        if args.command == "plan":
            prompts = prompt_fingerprints(bundle)
            comparisons = [
                {
                    "sample_id": sample.id,
                    "category": sample.category,
                    "strategy": strategy,
                }
                for sample in bundle.evaluation_samples
                for strategy in ("ZERO_SHOT", "FEW_SHOT")
            ]
            print(
                json.dumps(
                    {
                        "dataset_id": bundle.manifest.dataset_id,
                        "dataset_version": bundle.manifest.version,
                        "dataset_status": bundle.manifest.status,
                        "real_execution_ready": bundle.manifest.status == "frozen"
                        and all(
                            ref.review.status == "frozen"
                            for ref in bundle.references.values()
                        ),
                        "evaluation_count": len(bundle.evaluation_samples),
                        "dev_count": len(bundle.dev_samples),
                        "planned_calls": len(bundle.evaluation_samples) * 2,
                        "comparisons": comparisons,
                        "prompts": [
                            prompt.model_dump(mode="json") for prompt in prompts
                        ],
                        "inference_performed": False,
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0

        settings = get_settings()
        config = LLMGenerationConfig(
            max_output_tokens=settings.max_output_tokens,
            timeout_seconds=settings.analysis_timeout_seconds,
        )
        if args.command == "run":
            if args.provider == "gemini":
                _validate_real_execution(
                    bundle,
                    confirm_real=args.confirm_real,
                    max_calls=args.max_calls,
                    settings=settings,
                )
            elif args.max_calls < 1:
                raise ValueError("max-calls must be positive.")
            model = _configured_model(args.provider, settings)
            manifest = build_manifest(
                args.experiment_id,
                bundle,
                provider=args.provider,
                model=model,
                generation_config=config,
                planned_calls=12,
            )
            run_dir = RUNS_ROOT / args.experiment_id
            _write_manifest(run_dir / "manifest.json", manifest)
            provider, model, settings = _provider(args.provider)
        else:
            manifest = _load_manifest(args.experiment_id)
            model = _configured_model(manifest.provider, settings)
            if manifest.provider == "gemini":
                _validate_real_execution(
                    bundle,
                    confirm_real=args.confirm_real,
                    max_calls=args.max_calls,
                    settings=settings,
                )
            _validate_existing_manifest(manifest, bundle, model, config)
            if args.max_calls < 1:
                raise ValueError("max-calls must be positive.")
            provider, model, settings = _provider(manifest.provider)

        logging.basicConfig(level=logging.INFO, format="%(message)s")
        records = asyncio.run(
            _run_and_close_provider(
                bundle,
                manifest,
                provider,
                output_dir=RUNS_ROOT / args.experiment_id,
                max_calls=args.max_calls,
                daily_call_limit=settings.max_calls_per_day,
                retry_failed=bool(getattr(args, "retry_failed", False)),
                lock_enabled=not manifest.is_fake,
            )
        )
        print(
            json.dumps(
                {
                    "experiment_id": manifest.experiment_id,
                    "new_attempts": len(records),
                    "completed": sum(
                        record.status == "completed" for record in records
                    ),
                    "failed": sum(record.status == "failed" for record in records),
                    "is_fake": manifest.is_fake,
                    "results_file": str(
                        RUNS_ROOT / args.experiment_id / "executions.jsonl"
                    ),
                },
                ensure_ascii=False,
            )
        )
        return 0
    except (OSError, ValueError) as error:
        print(f"experiment error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
