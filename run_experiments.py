from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path

from sorting import AVAILABLE_ALGORITHMS, build_algorithms
from telemetry import initialize_telemetry
from telemetry.logging_config import setup_logging
from telemetry.metrics import OTEL_METRICS_AVAILABLE
from telemetry.tracing import OTEL_AVAILABLE, Status, StatusCode, current_span_context
from utils.data_generator import (
    DEFAULT_BASE_SEED,
    DEFAULT_DATASET_SIZES,
    generate_datasets,
)
from utils.data_loader import load_dataset, load_dataset_values, resolve_dataset_files
from utils.results_writer import build_summary, write_results


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Executa todos os algoritmos de ordenação nos mesmos datasets."
    )
    parser.add_argument(
        "--algorithms",
        nargs="+",
        choices=list(AVAILABLE_ALGORITHMS.keys()),
        default=list(AVAILABLE_ALGORITHMS.keys()),
        help="Lista de algoritmos a executar.",
    )
    parser.add_argument(
        "--sizes",
        nargs="+",
        type=int,
        default=DEFAULT_DATASET_SIZES,
        help="Tamanhos dos datasets utilizados nos experimentos.",
    )
    parser.add_argument(
        "--repetitions",
        type=int,
        default=1,
        help="Quantidade de repetições por combinação dataset + algoritmo.",
    )
    parser.add_argument(
        "--base-seed",
        type=int,
        default=DEFAULT_BASE_SEED,
        help="Seed base usada durante a geração dos datasets.",
    )
    parser.add_argument(
        "--dataset-dir",
        type=Path,
        default=Path("datasets"),
        help="Diretório dos datasets JSON.",
    )
    parser.add_argument(
        "--manifest-dir",
        type=Path,
        default=Path("data"),
        help="Diretório do manifesto de datasets.",
    )
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=Path("results"),
        help="Diretório de saída dos resultados consolidados.",
    )
    parser.add_argument(
        "--logs-dir",
        type=Path,
        default=Path("logs"),
        help="Diretório dos logs estruturados.",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        help="Nível de log da execução.",
    )
    parser.add_argument(
        "--overwrite-datasets",
        action="store_true",
        help="Sobrescreve datasets existentes antes de executar os experimentos.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    logger = setup_logging(args.logs_dir, args.log_level)
    telemetry_runtime = initialize_telemetry()

    if not OTEL_AVAILABLE or not OTEL_METRICS_AVAILABLE:
        logger.warning(
            "OpenTelemetry não está instalado neste ambiente; o projeto seguirá "
            "com fallback local para logs e resultados consolidados, sem exportação OTLP.",
            extra={
                "event_name": "telemetry_fallback_enabled",
                "otel_tracing_available": OTEL_AVAILABLE,
                "otel_metrics_available": OTEL_METRICS_AVAILABLE,
            },
        )

    generate_datasets(
        output_dir=args.dataset_dir,
        manifest_dir=args.manifest_dir,
        sizes=args.sizes,
        base_seed=args.base_seed,
        overwrite=args.overwrite_datasets,
    )

    algorithms = build_algorithms(args.algorithms)
    dataset_files = resolve_dataset_files(args.dataset_dir, args.sizes)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    had_failures = False
    results: list[dict] = []

    logger.info(
        "Início da execução do experimento.",
        extra={
            "event_name": "experiment_start",
            "run_id": run_id,
            "algorithms": args.algorithms,
            "sizes": args.sizes,
            "repetitions": args.repetitions,
        },
    )

    tracer = telemetry_runtime.tracer
    with tracer.start_as_current_span(
        "sorting_experiment",
        attributes={
            "run.id": run_id,
            "run.algorithms": ", ".join(args.algorithms),
            "run.repetitions": args.repetitions,
        },
    ) as experiment_span:
        for dataset_file in dataset_files:
            dataset_payload = load_dataset(dataset_file)

            for repetition in range(1, args.repetitions + 1):
                for algorithm in algorithms:
                    logger.info(
                        "Algoritmo selecionado para execução.",
                        extra={
                            "event_name": "algorithm_selected",
                            "run_id": run_id,
                            "algorithm_name": algorithm.name,
                            "dataset_file": dataset_file.name,
                            "input_size": dataset_payload.size,
                            "repetition": repetition,
                        },
                    )

                    input_data = load_dataset_values(dataset_file)
                    timestamp = datetime.now(timezone.utc).isoformat()

                    with tracer.start_as_current_span(
                        "algorithm_execution",
                        attributes={
                            "sorting.algorithm_name": algorithm.name,
                            "sorting.dataset_file": dataset_file.name,
                            "sorting.input_size": dataset_payload.size,
                            "sorting.repetition": repetition,
                        },
                    ) as algorithm_span:
                        algorithm_span.add_event(
                            "dataset_loaded",
                            {
                                "sorting.dataset_file": dataset_file.name,
                                "sorting.input_size": dataset_payload.size,
                            },
                        )

                        logger.info(
                            "Início da execução do algoritmo.",
                            extra={
                                "event_name": "algorithm_start",
                                "run_id": run_id,
                                "algorithm_name": algorithm.name,
                                "dataset_file": dataset_file.name,
                                "input_size": dataset_payload.size,
                                "repetition": repetition,
                            },
                        )

                        try:
                            raw_result = algorithm.sort(input_data)
                            trace_id, span_id = _current_trace_identifiers()
                            anomalies = detect_anomalies(raw_result)

                            result = {
                                "timestamp": timestamp,
                                "status": "success",
                                "algorithm_name": raw_result["algorithm_name"],
                                "input_size": raw_result["input_size"],
                                "execution_time_ms": round(
                                    raw_result["execution_time_ms"], 6
                                ),
                                "comparisons": raw_result["comparisons"],
                                "swaps": raw_result["swaps"],
                                "recursion_depth_max": raw_result[
                                    "recursion_depth_max"
                                ],
                                "dataset_file": dataset_file.name,
                                "dataset_seed": dataset_payload.effective_seed,
                                "repetition": repetition,
                                "anomalies": anomalies,
                                "trace_id": trace_id,
                                "span_id": span_id,
                                "error_type": None,
                                "error_message": None,
                            }

                            algorithm_span.set_attributes(
                                {
                                    "sorting.execution_time_ms": result[
                                        "execution_time_ms"
                                    ],
                                    "sorting.comparisons": result["comparisons"],
                                    "sorting.swaps": result["swaps"],
                                    "sorting.recursion_depth_max": result[
                                        "recursion_depth_max"
                                    ],
                                }
                            )
                            algorithm_span.add_event(
                                "result_validated",
                                {
                                    "sorting.algorithm_name": algorithm.name,
                                    "sorting.input_size": dataset_payload.size,
                                },
                            )

                            if anomalies:
                                logger.warning(
                                    "Comportamento anômalo detectado.",
                                    extra={
                                        "event_name": "algorithm_anomaly",
                                        "run_id": run_id,
                                        "algorithm_name": algorithm.name,
                                        "dataset_file": dataset_file.name,
                                        "input_size": dataset_payload.size,
                                        "repetition": repetition,
                                        "anomalies": anomalies,
                                    },
                                )

                            telemetry_runtime.metrics.record_run(result)
                            logger.info(
                                "Fim da execução do algoritmo.",
                                extra={
                                    "event_name": "algorithm_end",
                                    "run_id": run_id,
                                    "algorithm_name": algorithm.name,
                                    "dataset_file": dataset_file.name,
                                    "input_size": dataset_payload.size,
                                    "repetition": repetition,
                                    "execution_time_ms": result["execution_time_ms"],
                                    "comparisons": result["comparisons"],
                                    "swaps": result["swaps"],
                                    "recursion_depth_max": result[
                                        "recursion_depth_max"
                                    ],
                                },
                            )
                            results.append(result)
                        except Exception as exc:
                            had_failures = True
                            algorithm_span.record_exception(exc)
                            algorithm_span.set_status(
                                Status(StatusCode.ERROR, str(exc))
                            )

                            trace_id, span_id = _current_trace_identifiers()
                            failure_result = {
                                "timestamp": timestamp,
                                "status": "error",
                                "algorithm_name": algorithm.name,
                                "input_size": dataset_payload.size,
                                "execution_time_ms": None,
                                "comparisons": None,
                                "swaps": None,
                                "recursion_depth_max": None,
                                "dataset_file": dataset_file.name,
                                "dataset_seed": dataset_payload.effective_seed,
                                "repetition": repetition,
                                "anomalies": [],
                                "trace_id": trace_id,
                                "span_id": span_id,
                                "error_type": type(exc).__name__,
                                "error_message": str(exc),
                            }
                            telemetry_runtime.metrics.record_run(failure_result)
                            results.append(failure_result)

                            logger.exception(
                                "Erro durante a execução do algoritmo.",
                                extra={
                                    "event_name": "algorithm_error",
                                    "run_id": run_id,
                                    "algorithm_name": algorithm.name,
                                    "dataset_file": dataset_file.name,
                                    "input_size": dataset_payload.size,
                                    "repetition": repetition,
                                    "error_type": type(exc).__name__,
                                },
                            )

        result_paths = write_results(results, args.results_dir)
        summary = build_summary(results)

        logger.info(
            "Fim da execução do experimento.",
            extra={
                "event_name": "experiment_end",
                "run_id": run_id,
                "total_runs": len(results),
                "result_files": {
                    key: str(path) for key, path in result_paths.items()
                },
            },
        )
        experiment_span.set_attribute("run.total_executions", len(results))

    telemetry_runtime.shutdown()
    print_summary(summary, result_paths, args.logs_dir / "experiments.jsonl")
    return 1 if had_failures else 0


def detect_anomalies(result: dict) -> list[str]:
    anomalies: list[str] = []

    if result["input_size"] > 1 and result["comparisons"] <= 0:
        anomalies.append("comparisons_not_recorded")

    if result["execution_time_ms"] <= 0:
        anomalies.append("non_positive_execution_time")

    if (
        result["algorithm_name"] == "quick_sort"
        and result["input_size"] > 0
        and result["recursion_depth_max"] <= 0
    ):
        anomalies.append("missing_recursion_depth")

    return anomalies


def print_summary(summary: dict, result_paths: dict[str, Path], log_file: Path) -> None:
    print("\nResumo final dos experimentos")
    print("-" * 72)
    print(
        f"{'Algoritmo':<20}{'Execuções':<12}"
        f"{'Sucesso':<10}{'Média (ms)':<15}{'Máx (ms)':<15}"
    )
    print("-" * 72)

    for algorithm_name, metrics in summary.items():
        average_ms = (
            f"{metrics['average_execution_time_ms']:.6f}"
            if metrics["average_execution_time_ms"] is not None
            else "n/a"
        )
        max_ms = (
            f"{metrics['max_execution_time_ms']:.6f}"
            if metrics["max_execution_time_ms"] is not None
            else "n/a"
        )
        print(
            f"{algorithm_name:<20}{metrics['executions']:<12}"
            f"{metrics['successful_executions']:<10}{average_ms:<15}{max_ms:<15}"
        )

    print("-" * 72)
    print("Arquivos gerados:")
    for label, path in result_paths.items():
        print(f"- {label}: {path}")
    print(f"- logs: {log_file}")


def _current_trace_identifiers() -> tuple[str | None, str | None]:
    span_context = current_span_context()
    if span_context and span_context.is_valid:
        return (
            format(span_context.trace_id, "032x"),
            format(span_context.span_id, "016x"),
        )
    return None, None


if __name__ == "__main__":
    raise SystemExit(main())
