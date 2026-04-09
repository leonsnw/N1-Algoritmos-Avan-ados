from __future__ import annotations

from dataclasses import dataclass

try:
    from opentelemetry import metrics
    from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
    from opentelemetry.sdk.metrics import MeterProvider
    from opentelemetry.sdk.metrics.export import (
        ConsoleMetricExporter,
        PeriodicExportingMetricReader,
    )
    from opentelemetry.sdk.resources import Resource

    OTEL_METRICS_AVAILABLE = True
except ModuleNotFoundError:
    OTEL_METRICS_AVAILABLE = False

    class Resource:  # type: ignore[override]
        pass

    class MeterProvider:  # type: ignore[override]
        def shutdown(self) -> None:
            return None

from telemetry.tracing import TelemetrySettings


@dataclass(slots=True)
class MetricInstruments:
    runs_total: object | None
    execution_time_ms: object | None
    input_size: object | None
    comparisons: object | None
    swaps: object | None
    recursion_depth_max: object | None

    def record_run(self, result: dict) -> None:
        if not OTEL_METRICS_AVAILABLE:
            return

        attributes = {
            "algorithm_name": result["algorithm_name"],
            "input_size": result["input_size"],
            "dataset_file": result["dataset_file"],
            "status": result["status"],
        }

        self.runs_total.add(1, attributes)

        if result["status"] != "success":
            return

        self.execution_time_ms.record(result["execution_time_ms"], attributes)
        self.input_size.record(result["input_size"], attributes)
        self.comparisons.record(result["comparisons"], attributes)
        self.swaps.record(result["swaps"], attributes)
        self.recursion_depth_max.record(result["recursion_depth_max"], attributes)


def configure_metrics(settings: TelemetrySettings, resource: Resource):
    if not OTEL_METRICS_AVAILABLE:
        return (
            MetricInstruments(
                runs_total=None,
                execution_time_ms=None,
                input_size=None,
                comparisons=None,
                swaps=None,
                recursion_depth_max=None,
            ),
            MeterProvider(),
        )

    metric_readers = []

    if settings.otlp_endpoint:
        metric_readers.append(
            PeriodicExportingMetricReader(
                OTLPMetricExporter(
                    endpoint=settings.otlp_endpoint,
                    insecure=settings.otlp_insecure,
                ),
                export_interval_millis=settings.metric_export_interval_ms,
            )
        )

    if settings.console_metrics:
        metric_readers.append(
            PeriodicExportingMetricReader(
                ConsoleMetricExporter(),
                export_interval_millis=settings.metric_export_interval_ms,
            )
        )

    meter_provider = MeterProvider(resource=resource, metric_readers=metric_readers)
    metrics.set_meter_provider(meter_provider)
    meter = metrics.get_meter(settings.service_name, settings.service_version)

    instruments = MetricInstruments(
        runs_total=meter.create_counter(
            name="sorting_runs_total",
            description="Número total de execuções instrumentadas.",
            unit="1",
        ),
        execution_time_ms=meter.create_histogram(
            name="sorting_execution_time_ms",
            description="Tempo total de execução por algoritmo.",
            unit="ms",
        ),
        input_size=meter.create_histogram(
            name="sorting_input_size",
            description="Tamanho do dataset processado.",
            unit="1",
        ),
        comparisons=meter.create_histogram(
            name="sorting_comparisons",
            description="Quantidade de comparações registradas na execução.",
            unit="1",
        ),
        swaps=meter.create_histogram(
            name="sorting_swaps",
            description="Quantidade de trocas ou movimentações registradas.",
            unit="1",
        ),
        recursion_depth_max=meter.create_histogram(
            name="sorting_recursion_depth_max",
            description="Profundidade máxima de recursão observada.",
            unit="1",
        ),
    )

    return instruments, meter_provider
