from mcp_marketing.worker.handlers import default_registry

MAINTENANCE = {"cache_cleanup", "ops_watch", "retention", "usage_rollup"}


def test_standalone_registry_only_runs_maintenance() -> None:
    assert set(default_registry(standalone=True).kinds()) == MAINTENANCE


def test_integrated_registry_keeps_collectors() -> None:
    kinds = set(default_registry().kinds())
    assert MAINTENANCE < kinds
    assert {"web_scrape", "kb_ingest", "intel_pipeline"} <= kinds
