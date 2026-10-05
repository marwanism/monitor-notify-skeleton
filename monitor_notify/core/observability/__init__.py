"""Observability layer: call audit, health, reports, log buffer.

The log buffer and health sampler are installed at process startup and
consumed by the /report Discord command. The call audit is written by
the browser session manager for every outbound request. All three are
disabled or no-op if the corresponding directory is not writable.
"""