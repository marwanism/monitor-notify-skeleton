"""Observability layer.

Three components:

  - call_audit (committed earlier): append-only ledger of every outbound
    source call.
  - health_sampler + health_aggregator: in-process and cross-container
    health history for the /report command.
  - health: the HTTP endpoint Railway's healthcheck and the aggregator
    both reach.

The log ring buffer (committed with logging_config) is consumed by the
log analysis piece of /report.
"""

from .call_audit import SourceCallAudit
from .health import build_health_snapshot, start_health_server
from .health_aggregator import (
    ContainerSamples,
    build_fleet_aggregate_section,
    compute_fleet_coverage,
    fetch_all_peers,
    local_samples,
)
from .health_sampler import (
    HealthSample,
    HealthSampler,
    get_sampler,
    start_sampler,
    stop_sampler,
)

__all__ = [
    "ContainerSamples",
    "HealthSample",
    "HealthSampler",
    "SourceCallAudit",
    "build_fleet_aggregate_section",
    "build_health_snapshot",
    "compute_fleet_coverage",
    "fetch_all_peers",
    "get_sampler",
    "local_samples",
    "start_health_server",
    "start_sampler",
    "stop_sampler",
]