# TASK-24 — Observability: Health, Metrics, Laporan Token & Penghematan

| Item | Nilai |
|---|---|
| Milestone | M6 Production |
| Prioritas | P0 (laporan penghematan P1) |
| Estimasi | 3 hari |
| Dependensi | TASK-04, TASK-05, TASK-06, TASK-07 |
| Referensi | PRD FR-01, FR-26, NFR-10 · DATABASE §4.1, §6 |

## Tujuan
Operator dapat mengetahui apakah MCP sehat, berapa token/biaya yang dipakai per tool/klien/agent, dan **berapa token yang dihemat** dibanding baseline — bukti terukur untuk tujuan utama proyek.

## Spesifikasi

### Health
- `GET /health/live` → 200 bila proses hidup.
- `GET /health/ready` → cek DB (`SELECT 1` + ekstensi vector), Gateway (`GET /v1/models` cache 30 s), Dashboard (`GET /health` di luar prefix `/api/v1`, cache 30 s), worker heartbeat (≤ 60 s), outbox backlog; respons `{status: ok|degraded|down, checks{…}}`; `down` hanya bila DB gagal.

### Metrics Prometheus (`/metrics`, opsional basic auth)
- `mcp_tool_calls_total{tool,status}`, `mcp_tool_latency_seconds{tool}` (histogram), `mcp_tool_output_tokens{tool}` (histogram), `mcp_tool_cache_hits_total{tool}`.
- `mcp_llm_tokens_total{purpose,route,type=prompt|completion}`, `mcp_llm_latency_seconds{route}`, `mcp_llm_errors_total{code}`.
- `mcp_jobs{kind,status}` (gauge), `mcp_job_duration_seconds{kind}`, `mcp_runs_active`, `mcp_runs_total{trigger,status}`.
- `mcp_webhook_sent_total{status}`, `mcp_outbox_pending`, `mcp_external_units_total{provider}` (post X/Threads, permintaan Trends).
- `mcp_browser_profiles_locked`.

### Rollup & laporan
- Job `usage_rollup` (tiap 10 menit) agregasi `tool_calls` + `llm_calls` → `usage_daily`.
- Admin API:
  - `GET /admin/usage?since&until&group_by=tool|client|agent|day` → calls, error rate, cache hit, output tokens, llm tokens, cost USD, external units.
  - `GET /admin/savings?since&until` → per tool: `baseline_tokens`, `output_tokens + llm_tokens`, penghematan % (definisi di MCP_SPEC §3 / TASK-05), plus total.
  - `GET /admin/runs/{run_id}` → langkah, tool, token per langkah (debug agent).
- CLI: `manage.py usage-report --month 2026-11 --format md` → laporan markdown untuk manajemen.

### Logging operasional
- Log `warning` bila: tool output dipotong keras, cache miss rate > 80% untuk tool ber-cache (per jam), job gagal berulang, outbox backlog > 50, Gateway `degraded`.
- Korelasi: `request_id` MCP dikirim ke Gateway (`X-Request-Id`) dan Dashboard → bisa ditelusuri lintas 3 sistem.

## Checklist Implementasi
- [x] Endpoint health live/ready.
- [ ] Semua metrics di atas + registrasi di pipeline/worker/outbox.
- [x] Rollup + endpoint usage/savings/runs.
- [x] CLI `usage-report`.
- [x] Warning operasional.
- [x] `docs/operations.md#monitoring` (contoh query PromQL & panel Grafana opsional).

## Pengujian
- Ready: DB mati → `down`; Gateway mati → `degraded`.
- Metrics bertambah sesuai skenario tool call (test registry Prometheus).
- Rollup: 1.000 tool_calls sintetis → angka `usage_daily` = agregasi SQL manual.
- Savings: dataset sintetis dengan baseline diketahui → persentase benar.

## Acceptance Criteria
1. Operator dapat menjawab "berapa token & biaya MCP bulan ini, per tool & per agent" dari satu perintah/endpoint.
2. Laporan penghematan tersedia dan dipakai di eval TASK-26.
3. Satu request dapat ditelusuri di log MCP, Gateway, dan Dashboard memakai `request_id` yang sama.

## Definition of Done
- [ ] Checklist & Acceptance Criteria terpenuhi; coverage ≥ 80%.
- [x] Dokumentasi monitoring terbit.
- [ ] Review disetujui.

## Status verifikasi — 2026-12-17

- Selesai: `/health/live`, `/health/ready` dengan status `ok|degraded|down` dan cek worker (tabel `mcp.worker_heartbeats`, migrasi 0009), outbox, Gateway, Dashboard (`mcp_marketing/server/readiness.py`, `tests/integration/test_readiness.py`), `/metrics` (9 metrik di `core/metrics.py`), rollup `usage_daily`, CLI `manage.py usage-report`, bagian monitoring di `documentation/operations.md`, `fail_under = 80` coverage di CI.
- Metrik tambahan: `mcp_tool_cache_hits_total`, `mcp_llm_latency_seconds{purpose}`, `mcp_llm_errors_total{code}`, `mcp_runs_active`, `mcp_job_duration_seconds`, gauge `mcp_jobs_queued{kind,status}` (bukan `mcp_jobs`, karena nama itu bentrok dengan counter `mcp_jobs_total`), dan `mcp_jobs_total` kini memakai status akhir sebenarnya. Worker membuka `/metrics` di `WORKER_METRICS_PORT` (default 4101). Label LLM memakai `purpose`, bukan `route`, agar jumlah seri tetap kecil. `mcp_external_units_total` dan `mcp_browser_profiles_locked` belum dibuat.
- Warning operasional: job `ops_watch` tiap 15 menit (`mcp_marketing/services/ops_watch.py`) untuk outbox, cache miss, job gagal berulang, dan Gateway; pipeline menulis `tool.output_hard_truncated`. Instalasi lama perlu `manage.py seed` sekali agar jadwal `ops_watch` terbuat.
- Endpoint admin `/admin/usage` (`group_by=tool|client|day`; agen tercakup lewat `client` karena tiap agen memakai key sendiri), `/admin/savings`, `/admin/runs/{id}` di `mcp_marketing/server/admin_usage.py`, tersedia juga di mode standalone. Kolom `external_units` belum ditampilkan.
- Belum: korelasi `request_id` lintas Gateway dan Dashboard belum diverifikasi.
