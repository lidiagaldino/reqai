from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from research.evaluation.blinding import write_blind_package
from research.evaluation.report import (
    build_report,
    initialize_annotations,
    load_annotations,
    load_pair_assessments,
    write_exports,
)
from research.experiments.models import ExecutionRecord, ExperimentManifest
from research.experiments.runner import (
    EVALUATION_ROOT,
    RESULTS_ROOT,
    RUNS_ROOT,
    load_bundle,
    read_execution_records,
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


def _read_run(experiment_id: str) -> tuple[ExperimentManifest, list[ExecutionRecord]]:
    run_dir = RUNS_ROOT / experiment_id
    manifest_path = run_dir / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Experiment manifest not found: {manifest_path}")
    manifest = ExperimentManifest.model_validate_json(
        manifest_path.read_text(encoding="utf-8")
    )
    records = read_execution_records(run_dir / "executions.jsonl")
    return manifest, records


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Avaliação humana e métricas de experimentos ReqAI."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    init_parser = subparsers.add_parser(
        "init", help="cria um arquivo pendente para revisão humana"
    )
    init_parser.add_argument("--experiment-id", required=True, type=_experiment_id)
    blind_parser = subparsers.add_parser(
        "blind", help="gera pacote cego e formulários, sem alterar os resultados brutos"
    )
    blind_parser.add_argument("--experiment-id", required=True, type=_experiment_id)
    export_parser = subparsers.add_parser(
        "export", help="calcula métricas e exporta JSON/CSV/Markdown"
    )
    export_parser.add_argument("--experiment-id", required=True, type=_experiment_id)
    export_parser.add_argument("--annotations", type=Path)
    export_parser.add_argument("--pair-assessments", type=Path)
    args = parser.parse_args(argv)

    try:
        manifest, records = _read_run(args.experiment_id)
        bundle = load_bundle()
        if manifest.dataset_sha256 != bundle.manifest.sha256:
            raise ValueError("Current B02 hashes differ from this experiment manifest.")
        if args.command == "init":
            destination = EVALUATION_ROOT / f"{args.experiment_id}.annotations.jsonl"
            count = initialize_annotations(args.experiment_id, records, destination)
            print(
                json.dumps(
                    {"annotation_file": str(destination), "pending_reviews": count}
                )
            )
            return 0
        if args.command == "blind":
            result = write_blind_package(
                args.experiment_id,
                records,
                {sample.id: sample for sample in bundle.evaluation_samples},
                bundle.references,
                EVALUATION_ROOT / "blind" / args.experiment_id,
                EVALUATION_ROOT / "internal" / f"{args.experiment_id}.blind-map.json",
            )
            print(json.dumps(result, ensure_ascii=False))
            return 0

        annotation_path = (
            args.annotations
            or EVALUATION_ROOT / f"{args.experiment_id}.annotations.jsonl"
        )
        annotations = load_annotations(annotation_path)
        pair_assessments = (
            load_pair_assessments(args.pair_assessments)
            if args.pair_assessments
            else []
        )
        report = build_report(
            args.experiment_id,
            records,
            {sample.id: sample for sample in bundle.evaluation_samples},
            bundle.references,
            annotations,
            min_request_interval_seconds=manifest.min_request_interval_seconds,
            pair_assessments=pair_assessments,
        )
        paths = write_exports(report, RESULTS_ROOT)
        print(
            json.dumps(
                {
                    "exports": [str(path) for path in paths],
                    "adjudicated": report["adjudicated_count"],
                }
            )
        )
        return 0
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"evaluation error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
