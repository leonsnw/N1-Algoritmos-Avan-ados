from __future__ import annotations

import os
from contextvars import ContextVar
from dataclasses import dataclass

try:
    from opentelemetry import trace as otel_trace
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import (
        BatchSpanProcessor,
        ConsoleSpanExporter,
        SimpleSpanProcessor,
    )
    from opentelemetry.trace import Status, StatusCode

    OTEL_AVAILABLE = True
except ModuleNotFoundError:
    OTEL_AVAILABLE = False

    @dataclass(frozen=True, slots=True)
    class Resource:  # type: ignore[override]
        attributes: dict

    @dataclass(frozen=True, slots=True)
    class Status:
        status_code: str
        description: str | None = None

    class StatusCode:
        ERROR = "ERROR"

    class TracerProvider:  # type: ignore[override]
        def shutdown(self) -> None:
            return None


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True, slots=True)
class TelemetrySettings:
    service_name: str
    service_version: str
    environment: str
    otlp_endpoint: str | None
    otlp_insecure: bool
    console_traces: bool
    console_metrics: bool
    metric_export_interval_ms: int


@dataclass(frozen=True, slots=True)
class NoOpSpanContext:
    trace_id: int = 0
    span_id: int = 0
    is_valid: bool = False


class NoOpSpan:
    def __init__(self, name: str, attributes: dict | None = None):
        self.name = name
        self.attributes = attributes or {}
        self._token = None

    def __enter__(self):
        self._token = _CURRENT_SPAN.set(self)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._token is not None:
            _CURRENT_SPAN.reset(self._token)

    def add_event(self, name: str, attributes: dict | None = None) -> None:
        return None

    def set_attributes(self, attributes: dict) -> None:
        return None

    def set_attribute(self, key: str, value) -> None:
        return None

    def record_exception(self, exc: Exception) -> None:
        return None

    def set_status(self, status: Status) -> None:
        return None

    def get_span_context(self) -> NoOpSpanContext:
        return NoOpSpanContext()


class NoOpTracer:
    def start_as_current_span(self, name: str, attributes: dict | None = None):
        return NoOpSpan(name=name, attributes=attributes)


_CURRENT_SPAN: ContextVar[NoOpSpan] = ContextVar(
    "current_noop_span",
    default=NoOpSpan("root"),
)


def load_telemetry_settings() -> TelemetrySettings:
    return TelemetrySettings(
        service_name=os.getenv("OTEL_SERVICE_NAME", "sorting-experiments"),
        service_version=os.getenv("OTEL_SERVICE_VERSION", "1.0.0"),
        environment=os.getenv("APP_ENV", "local"),
        otlp_endpoint=os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"),
        otlp_insecure=_as_bool(os.getenv("OTEL_EXPORTER_OTLP_INSECURE"), default=True),
        console_traces=_as_bool(os.getenv("OTEL_ENABLE_CONSOLE_TRACES")),
        console_metrics=_as_bool(os.getenv("OTEL_ENABLE_CONSOLE_METRICS")),
        metric_export_interval_ms=int(
            os.getenv("OTEL_METRIC_EXPORT_INTERVAL_MS", "5000")
        ),
    )


def build_resource(settings: TelemetrySettings) -> Resource:
    if not OTEL_AVAILABLE:
        return Resource(
            {
                "service.name": settings.service_name,
                "service.version": settings.service_version,
                "deployment.environment": settings.environment,
            }
        )

    return Resource.create(
        {
            "service.name": settings.service_name,
            "service.version": settings.service_version,
            "deployment.environment": settings.environment,
        }
    )


def configure_tracing(settings: TelemetrySettings, resource: Resource):
    if not OTEL_AVAILABLE:
        tracer_provider = TracerProvider()
        return NoOpTracer(), tracer_provider

    tracer_provider = TracerProvider(resource=resource)

    if settings.otlp_endpoint:
        otlp_exporter = OTLPSpanExporter(
            endpoint=settings.otlp_endpoint,
            insecure=settings.otlp_insecure,
        )
        tracer_provider.add_span_processor(BatchSpanProcessor(otlp_exporter))

    if settings.console_traces:
        tracer_provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))

    otel_trace.set_tracer_provider(tracer_provider)
    tracer = otel_trace.get_tracer(settings.service_name, settings.service_version)
    return tracer, tracer_provider


def current_span_context():
    if OTEL_AVAILABLE:
        return otel_trace.get_current_span().get_span_context()
    return _CURRENT_SPAN.get().get_span_context()
