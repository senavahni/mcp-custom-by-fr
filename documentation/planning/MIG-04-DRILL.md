# Latihan pemindahan data MCP (MIG-02/MIG-04)

Basis kode: c2898e3. PostgreSQL 18.6, pgvector 0.8.6, revisi Alembic 0008_knowledge_assets. Latihan memakai cluster lokal sekali pakai, bukan staging.

## Bukti standalone (MIG-02)

Database baru dibuat dengan `bootstrap.sql -v standalone=true`, lalu `migrate`, `seed`, server dan worker dijalankan dengan `STANDALONE=true`.

| Pemeriksaan | Hasil |
|---|---|
| `/health/ready` | `{"status":"ok","db":true,"vector":true}` |
| Handler worker | `cache_cleanup`, `retention`, `usage_rollup` saja |
| SDK dan `McpClientService` dari build Dashboard, key `toolbox,job` | Discovery `toolbox_list, job_status, job_wait, job_cancel, job_list`; `job_list` berhasil |
| Key dengan toolset `toolbox` saja | Ditolak: `job_list` tidak tersedia |
| `manage.py db-check` | Lulus setelah pemeriksaan grant tabel Dashboard dilewati pada mode standalone |

Pemeriksaan ini terotomasi di `tests/integration/test_standalone.py` dan `tests/unit/test_standalone_worker.py`.

Toolset yang aktif pada standalone (`toolbox`, `data`, `job`, `gateway` bila `STANDALONE_GATEWAY=true`) tidak membaca tabel Dashboard.

## Prosedur cutover yang dilatih (MIG-04)

1. Hentikan server dan worker. Job yang sedang antre atau berjalan dibiarkan apa adanya.
2. `pg_dump -Fc -n mcp -d <db asal> -f mcp.dump`
3. Pada database target: `createdb`, jalankan `bootstrap.sql` dengan password role yang sama, `DROP SCHEMA mcp CASCADE`, lalu `pg_restore --exit-on-error -d <db target> mcp.dump`. Bootstrap menyiapkan role, ekstensi, grant database, dan pengaturan role. Dump membawa tabel, data, pemilik, dan ACL skema.
4. Rekonsiliasi per tabel skema `mcp`: jumlah baris dan `md5(string_agg(t::text ORDER BY t::text))` pada kedua database harus sama.
5. Jalankan `manage.py db-check`, server, dan worker terhadap target dengan `MCP_KEY_PEPPER` yang sama, lalu jalankan `scripts/smoke_dashboard.cjs` dengan key klien lama.
6. Rollback: hentikan target, jalankan kembali terhadap database asal, ulangi smoke.

Langkah 2–4 dijalankan oleh `scripts/drill_restore.py --source <asal> --target <tujuan> [--standalone]`. Skrip keluar dengan kode 1 bila ada tabel yang tidak cocok dan mencetak status `jobs` serta `webhook_outbox` pada kedua sisi.

## Hasil

| Langkah | Hasil |
|---|---|
| Rekonsiliasi | 57 tabel, 6.010 baris, 0 selisih |
| Job dalam perjalanan | `queued` dan `running` (heartbeat basi, worker mati) ikut terbawa. Worker target me-reap job `running`, lalu keduanya `succeeded` |
| Boot target | Ready, key lama diterima, discovery dan `job_list` dari SDK Dashboard berhasil |
| Rollback ke database asal | Ready, smoke berhasil |

## Belum tercakup

- Pembacaan langsung tabel Dashboard masih dipakai toolset `db`, `kb`, `task`, `tpl`, dan sinkron KB (`mcp_marketing/models/dashboard.py`). Pada mode terintegrasi, akses ini perlu diganti dengan API Dashboard. Kebutuhan endpoint dan urutan migrasinya ada di [DASHBOARD-READ-API](DASHBOARD-READ-API.md).
- `webhook_outbox` kosong pada latihan ini karena outbox tidak aktif pada standalone. Rekonsiliasi outbox perlu diulang pada salinan instalasi terintegrasi.
- Ulangi latihan di staging dengan salinan data produksi sebelum cutover.
