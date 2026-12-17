"""Metrik Prometheus. Server: `/metrics`. Worker: port `WORKER_METRICS_PORT` (TASK-24)."""

from prometheus_client import Counter, Gauge, Histogram

TOOL_CALLS = Counter("mcp_tool_calls_total", "Jumlah tool call", ["tool", "status"])
TOOL_LATENCY = Histogram(
    "mcp_tool_latency_seconds",
    "Latensi tool call",
    ["tool"],
    buckets=(0.005, 0.02, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 20, 30),
)
TOOL_OUTPUT_TOKENS = Counter("mcp_tool_output_tokens_total", "Token output tool ke LLM", ["tool"])
TOOL_CACHE_HITS = Counter("mcp_tool_cache_hits_total", "Tool call dijawab dari cache", ["tool"])
WEBHOOK_SENT = Counter("mcp_webhook_sent_total", "Webhook ke Dashboard", ["status"])
WEBHOOK_LATENCY = Histogram("mcp_webhook_latency_seconds", "Latensi webhook Dashboard")
OUTBOX_PENDING = Gauge("mcp_outbox_pending", "Event outbox pending")
RUNS_TOTAL = Counter("mcp_runs_total", "Agent run", ["trigger", "status"])
RUNS_ACTIVE = Gauge("mcp_runs_active", "Agent run yang sedang berjalan di proses ini")
LLM_TOKENS = Counter("mcp_llm_tokens_total", "Token LLM via Gateway", ["purpose", "kind"])
LLM_LATENCY = Histogram(
    "mcp_llm_latency_seconds",
    "Latensi panggilan LLM ke Gateway (tanpa cache hit)",
    ["purpose"],
    buckets=(0.25, 0.5, 1, 2, 5, 10, 20, 40, 60, 120),
)
LLM_ERRORS = Counter("mcp_llm_errors_total", "Panggilan LLM gagal", ["code"])
JOBS_TOTAL = Counter("mcp_jobs_total", "Job selesai diproses worker", ["kind", "status"])
# bukan "mcp_jobs": nama itu sudah dipakai counter mcp_jobs_total
JOBS = Gauge(
    "mcp_jobs_queued", "Job queued/running per kind (dihitung worker tiap 15 s)", ["kind", "status"]
)
JOB_DURATION = Histogram(
    "mcp_job_duration_seconds",
    "Lama eksekusi job",
    ["kind"],
    buckets=(0.5, 1, 5, 15, 30, 60, 120, 300, 600, 1800),
)
