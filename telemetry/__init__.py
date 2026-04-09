from __future__ import annotations

from dataclasses import dataclass

from telemetry.metrics import MetricInstruments, configure_metrics
from telemetry.tracing import (
    TelemetrySettings,
    build_resource,
    configure_tracing,
    load_telemetry_settings,
)


@dataclass(slots=True)
class TelemetryRuntime:
    settings: TelemetrySettings
    tracer: object
    metrics: MetricInstruments
    tracer_provider: object
    meter_provider: object

    def shutdown(self) -> None:
        self.meter_provider.shutdown()
        self.tracer_provider.shutdown()


def initialize_telemetry(
    settings: TelemetrySettings | None = None,
) -> TelemetryRuntime:
    resolved_settings = settings or load_telemetry_settings()
    resource = build_resource(resolved_settings)
    tracer, tracer_provider = configure_tracing(resolved_settings, resource)
    metric_instruments, meter_provider = configure_metrics(resolved_settings, resource)

    return TelemetryRuntime(
        settings=resolved_settings,
        tracer=tracer,
        metrics=metric_instruments,
        tracer_provider=tracer_provider,
        meter_provider=meter_provider,
    )
