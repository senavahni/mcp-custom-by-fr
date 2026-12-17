"""Registrasi handler job: pemeliharaan, web, sosial, Trends (TASK-14..17), KB (TASK-19), intel."""

from mcp_marketing.worker.handlers.base import HandlerRegistry
from mcp_marketing.worker.handlers.kb import KbIngestHandler, KbSyncDashboardHandler
from mcp_marketing.worker.handlers.knowledge import KnAssetIngestHandler
from mcp_marketing.worker.handlers.maintenance import (
    CacheCleanupHandler,
    OpsWatchHandler,
    RetentionHandler,
    UsageRollupHandler,
)
from mcp_marketing.worker.handlers.sentiment import SentimentAnalyzeHandler
from mcp_marketing.worker.handlers.social import ThreadsSearchHandler, XSearchHandler
from mcp_marketing.worker.handlers.trends import (
    TrendsInterestHandler,
    TrendsRegionHandler,
    TrendsRelatedHandler,
)
from mcp_marketing.worker.handlers.web import (
    BrowserProfileCheckHandler,
    BrowserProfileLoginHandler,
    WebCrawlHandler,
    WebExtractHandler,
    WebScrapeHandler,
)


def default_registry(*, standalone: bool = False) -> HandlerRegistry:
    # impor di sini: pipeline intel mengimpor submodul handler (hindari impor melingkar paket)
    from mcp_marketing.services.intel.pipeline import IntelPipelineHandler

    registry = HandlerRegistry()
    maintenance = (
        CacheCleanupHandler(),
        RetentionHandler(),
        UsageRollupHandler(),
        OpsWatchHandler(),
    )
    if standalone:
        for maintenance_handler in maintenance:
            registry.register(maintenance_handler)
        return registry
    handlers = (
        *maintenance,
        WebScrapeHandler(),
        WebCrawlHandler(),
        WebExtractHandler(),
        BrowserProfileCheckHandler(),
        BrowserProfileLoginHandler(),
        XSearchHandler(),
        ThreadsSearchHandler(),
        TrendsInterestHandler(),
        TrendsRegionHandler(),
        TrendsRelatedHandler(),
        KbIngestHandler(),
        KbSyncDashboardHandler(),
        KnAssetIngestHandler(),
        SentimentAnalyzeHandler(),
        IntelPipelineHandler(),
    )
    for handler in handlers:
        registry.register(handler)
    return registry
