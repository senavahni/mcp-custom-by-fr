# Operasional — MCP Marketing

## Database

### Bootstrap (sekali, superuser)
```bat
scripts\db-bootstrap.bat marketing_dashboard postgres
```
Menjalankan `scripts/sql/bootstrap.sql`: ekstensi `pgcrypto` (+ `vector` bila tersedia), role
`mcp_owner` (pemilik schema `mcp`, hanya untuk migrasi) dan `mcp_app` (runtime), schema `mcp`,
default privileges, grant baca **berkolom** ke tabel Dashboard. Aman dijalankan ulang (password role
diperbarui). Nama role bisa diganti: `psql -v owner_role=... -v app_role=...`.

### Migrasi
```bat
scripts\migrate.bat              & rem = manage.py migrate (head; berhenti di 0001 bila pgvector belum ada)
scripts\conda-run.bat alembic downgrade -1
```
Alembic hanya menyentuh schema `mcp` (`include_object`); tabel `public` milik Prisma tidak pernah
di-autogenerate/di-drop. Setelah pgvector dipasang: jalankan ulang `db-bootstrap.bat` lalu `migrate.bat`.

### Tabel Dashboard baru
Bila Dashboard menambah tabel `public` yang perlu dibaca MCP, tambahkan grant manual:
```sql
GRANT SELECT ON public.<tabel_baru> TO mcp_app;          -- atau GRANT SELECT (kolom, …)
```
`manage.py db-check` menampilkan versi PostgreSQL/pgvector, revisi Alembic, dan cek grant
(`users.email` harus **False**).

## Server

| Hal | Perintah / lokasi |
|---|---|
| Start | `scripts\start-server.bat` (uvicorn `:4100`, graceful 25 s) |
| Stop | `scripts\stop-all.bat` (graceful lewat file stop; paksa setelah 45 s) atau `scripts\stopctl.py --only server` |
| Update | `scripts\update.bat` (stop, `git pull`, pip install lock, migrate, db-check, start) |
| Health | `GET /health/live`; `GET /health/ready` → `ok`, `degraded`, atau `down` (lihat di bawah) |
| Metrics | `GET /metrics` (tool latency, webhook, outbox pending, runs, token LLM) |
| Log | stdout + `logs\mcp-YYYY-MM-DD.log` (JSON, 14 file, secret disamarkan) |
| Klien | `manage.py create-client / list-clients / revoke-client / rotate-client` atau `/admin/clients` (key admin) |
| Hapus data atas permintaan | `manage.py data-erase --author @handle` atau `--url <URL>` untuk menghitung, ulangi dengan `--yes` untuk menghapus; prosedur lengkap di [kebijakan scraping §7](policy/scraping-privacy.md) |

`/health/ready` memberi `status` dan `checks`:

| Status | HTTP | Arti |
|---|---|---|
| `ok` | 200 | Semua cek lulus |
| `degraded` | 200 | Server melayani, tetapi `degraded` menyebut cek yang gagal (lihat tabel berikut) |
| `down` | 503 | Database tidak bisa dihubungi |

| Cek | Gagal bila | Langkah |
|---|---|---|
| `worker` | Tidak ada worker dengan heartbeat ≤ 60 s (`mcp.worker_heartbeats`) | Jalankan `scripts\start-worker.bat`; lihat log worker |
| `outbox` | Lebih dari 50 event `pending` | Lihat bagian Outbox webhook |
| `gateway` | `GET /v1/models` ke LLM Gateway gagal atau lewat 3 s (hasil di-cache 30 s) | Cek Gateway llm-genai dan `LLM_GATEWAY_API_KEY` |
| `dashboard` | `GET /health` Dashboard bukan 200 (hanya mode terintegrasi; cache 30 s) | Cek proses Dashboard dan `DASHBOARD_API_URL` |

Pencabutan key efektif ≤ 60 detik (cache auth). Proses server juga menjalankan **outbox sender**
(webhook ke Dashboard) dan **run supervisor** (timeout run > `AGENT_RUN_TIMEOUT_MINUTES`, melanjutkan run
aktif setelah restart).

## Worker

| Hal | Keterangan |
|---|---|
| Start/stop | `scripts\start-worker.bat`; Ctrl+C = graceful (job berjalan dikembalikan ke antrean, checkpoint tetap) |
| Paralel | `WORKER_CONCURRENCY` slot; aman menjalankan > 1 worker (`SKIP LOCKED`) |
| Metrik | `http://127.0.0.1:4101/metrics` (`WORKER_METRICS_PORT`; worker kedua di host yang sama: set `0` atau port lain) |
| Job macet | heartbeat 10 s; reaper mengembalikan job `running` tanpa heartbeat > 60 s ke `queued` (atau `failed WORKER_LOST` bila percobaan habis) |
| Jadwal bawaan | `cache_cleanup` tiap jam, `retention` 02:15, `usage_rollup` tiap 10 menit, `ops_watch` tiap 15 menit (zona `TIMEZONE`) |
| Job gagal | `SELECT id, kind, error FROM mcp.jobs WHERE status = 'failed' ORDER BY finished_at DESC LIMIT 20;` |
| Retry manual | `scripts\conda-run.bat python scripts\manage.py job-retry j_xxxxxxxxxx` |

## Outbox webhook

```sql
-- event yang tertahan / gagal per run
SELECT run_id, seq, event_type, status, attempts, last_http_status, last_error
FROM mcp.webhook_outbox WHERE status IN ('pending', 'failed') ORDER BY run_id, seq;
```
Event dikirim berurutan per run. `401` = secret/jam salah (cek `MCP_WEBHOOK_SECRET`), `409 RUN_NOT_ACTIVE`
= seluruh event pending run tersebut dibuang dan agent berhenti, `429/5xx` = retry backoff hingga
`WEBHOOK_MAX_RETRY_MINUTES`.

## Monitoring

| Sinyal | Sumber | Ambang perhatian |
|---|---|---|
| Kesiapan | `python scripts\healthcheck.py` (exit 0 hanya bila `ok`) atau `GET /health/ready` | `degraded` atau `down` |
| Error tool | `mcp_tool_calls_total{status!="ok"}` | Rasio error naik tajam |
| Latensi tool | `mcp_tool_latency_seconds` (histogram) | p95 > 5 s untuk tool baca |
| Cache tool | `mcp_tool_cache_hits_total{tool}` dibanding `mcp_tool_calls_total{tool}` | Hit rate turun tajam |
| Token LLM | `mcp_llm_tokens_total{purpose,kind}` | Lonjakan dibanding hari biasa |
| LLM | `mcp_llm_latency_seconds{purpose}`, `mcp_llm_errors_total{code}` | p95 > 20 s; error (mis. `RATE_LIMITED`) naik |
| Webhook | `mcp_webhook_sent_total{status}`, `mcp_webhook_latency_seconds`, `mcp_outbox_pending` | Outbox pending > 50 |
| Run agen | `mcp_runs_total{trigger,status}`, `mcp_runs_active` | Banyak `failed`/`timeout` |
| Job (worker, `http://127.0.0.1:4101/metrics`) | `mcp_jobs_total{kind,status}`, `mcp_job_duration_seconds{kind}`, `mcp_jobs_queued{kind,status}` | `failed` berulang, `queued` terus naik |

Contoh PromQL:

```promql
sum(rate(mcp_tool_calls_total{status!="ok"}[5m])) / sum(rate(mcp_tool_calls_total[5m]))
histogram_quantile(0.95, sum by (le, tool) (rate(mcp_tool_latency_seconds_bucket[5m])))
sum by (purpose) (increase(mcp_llm_tokens_total[1d]))
max(mcp_outbox_pending)
```

Laporan bulanan per tool (panggilan, error, cache hit, token, biaya, penghematan terhadap baseline):

```bat
scripts\conda-run.bat python scripts\manage.py usage-report --month 2026-11 > laporan-2026-11.md
```

Angka laporan berasal dari `mcp.usage_daily` yang diisi job `usage_rollup` tiap 10 menit.

Data yang sama tersedia lewat endpoint admin (key `is_admin`, di mode standalone maupun terintegrasi). Rentang tanggal inklusif dalam zona `TIMEZONE`; default 30 hari terakhir, maksimal 366 hari.

| Endpoint | Isi |
|---|---|
| `GET /admin/usage?since=2026-11-01&until=2026-11-30&group_by=tool` | Panggilan, error rate, cache hit rate, token output/LLM, biaya, dan penghematan per `tool`, `client`, atau `day`, plus total |
| `GET /admin/savings?since&until` | Per tool: `baseline_tokens`, `used_tokens`, `saved_tokens`, `savings_pct`, plus total |
| `GET /admin/runs/{run_id}` | Status run, token terpakai, dan tiap langkah (peran, tool, token, isi) untuk menelusuri perilaku agen |

## Rotasi secret

| Secret | Langkah |
|---|---|
| Key klien | `manage.py rotate-client <nama> --overlap-hours 24`, kirim key baru ke pemilik aplikasi. Key lama berlaku sampai masa tumpang habis; tanpa `--overlap-hours` key lama langsung tidak berlaku. Revoke mengakhiri masa tumpang. |
| `MCP_WEBHOOK_SECRET` | 1) Di Dashboard isi `MCP_WEBHOOK_SECRET_PREVIOUS` dengan nilai lama dan `MCP_WEBHOOK_SECRET` dengan nilai baru, lalu restart Dashboard. 2) Ganti nilai di `.env` MCP dan restart server. Event outbox ditandatangani saat dikirim, jadi event tertunda otomatis memakai secret baru. 3) Setelah `mcp_outbox_pending` 0 dan tidak ada `401`, hapus `_PREVIOUS` di Dashboard. Butuh dukungan `_PREVIOUS` di Dashboard (lihat [catatan Dashboard](handoff/marketingdashboardjtp.md)). |
| `MCP_SERVER_API_KEY`, `MCP_SERVICE_TOKEN` | Ganti di `.env` MCP dan Dashboard pada jendela pemeliharaan yang sama, lalu restart keduanya. Belum ada masa tumpang. |
| `LLM_GATEWAY_API_KEY` | Buat key baru di Gateway, ganti `.env` MCP, restart server dan worker, lalu cabut key lama di Gateway. Key per agen: `manage.py gateway-keys`. |

Lihat juga [deployment](deployment.md) dan [integrasi klien](client-integration.md).

### Warning operasional

Job `ops_watch` (tiap 15 menit) dan pipeline menulis log `warning` dengan nama event tetap. Cari nama event ini di `logs\mcp-*.log` atau pasang alert di pengumpul log.

| Event | Kondisi |
|---|---|
| `ops.outbox_backlog` | Lebih dari 50 event outbox `pending` |
| `ops.cache_miss_high` | Tool ber-cache dengan miss rate > 80% dalam 1 jam (minimal 20 panggilan) |
| `ops.job_failing` | 3 job atau lebih dari satu `kind` gagal dalam 1 jam |
| `ops.gateway_degraded` | `GET /v1/models` ke Gateway gagal atau lewat 3 s |
| `tool.output_hard_truncated` | Output tool melewati batas keras `TOOL_OUTPUT_HARD_TOKENS` dan dipotong |
