# Deployment MCP Marketing

Panduan memasang MCP pada satu mesin Windows. Instalasi pertama mengikuti [README](../README.md). Dokumen ini menambahkan pilihan mode, pemeriksaan sebelum go-live, autostart, pembaruan, dan pemindahan database.

## Pilih mode

| Mode | Kapan dipakai | Pengaturan `.env` | Database |
|---|---|---|---|
| Terintegrasi | Dashboard memakai agen (`pm`, `intel`), task, template, KB | `STANDALONE=false` (default). Isi `MCP_SERVER_API_KEY`, `MCP_WEBHOOK_SECRET`, `MCP_SERVICE_TOKEN` sama dengan `.env` Dashboard | Database Dashboard. `bootstrap.sql` memberi grant baca ke tabel `public` |
| Standalone | Proyek lain hanya butuh tool umum (`toolbox`, `data`, `job`) dan opsional model llm-genai | `STANDALONE=true`. Tambah `STANDALONE_GATEWAY=true` dan `LLM_GATEWAY_*` untuk toolset `gateway` | Database sendiri. Jalankan bootstrap dengan `-v standalone=true` |

Pada standalone, konsol admin, upload, agent runtime, outbox webhook, dan key sistem Dashboard tidak aktif. Worker hanya menjalankan job pemeliharaan.

```bat
rem bootstrap database standalone (superuser), lalu migrasi dan seed
psql -v standalone=true -v owner_pw=... -v app_pw=... -d mcp -f scripts\sql\bootstrap.sql
scripts\migrate.bat
scripts\conda-run.bat python scripts\manage.py seed
scripts\conda-run.bat python scripts\manage.py db-check
```

## Pemeriksaan sebelum go-live

1. `scripts\check.bat` berakhir `CHECK OK` dan `scripts\test.bat -m integration` lulus.
2. Secret produksi dibuat baru, bukan disalin dari dev. `APP_ENV=prod` menolak start bila masih ada nilai `CHANGE_ME` yang dipakai mode tersebut.
3. `manage.py db-check` menunjukkan revisi Alembic `head`, pgvector terpasang, dan grant sesuai mode.
4. `python scripts\healthcheck.py` keluar dengan kode 0 dan `GET /metrics` terbaca.
5. Klien produksi dibuat dengan toolset minimum (`manage.py create-client`). Key tampil sekali; simpan di secret manager klien.
6. Mode terintegrasi: `pytest -m contract` lulus terhadap build Dashboard yang akan dirilis (lihat [laporan kontrak](contract-report.md)).
7. Gateway: key project `mcp-marketing` aktif dan kuota harian disetel (`scripts\conda-run.bat python scripts\smoke_gateway.py`).
8. Jadwal `cache_cleanup`, `retention`, `usage_rollup`, dan `ops_watch` ada di `mcp.schedules` (dibuat `seed`; instalasi lama jalankan `seed` lagi untuk menambah `ops_watch`).

## Autostart dengan Task Scheduler

Buat dua task "At log on" untuk user layanan, tanpa hak admin:

| Task | Program | Argumen | Mulai di |
|---|---|---|---|
| `mcp-marketing server` | `<repo>\scripts\start-server.bat` | — | `<repo>` |
| `mcp-marketing worker` | `<repo>\scripts\start-worker.bat` | — | `<repo>` |

Centang "Restart if the task fails" (setiap 1 menit, 3 kali). Untuk pemantauan, buat task terjadwal tiap 5 menit yang menjalankan `scripts\conda-run.bat python scripts\healthcheck.py`. Exit code bukan 0 berarti MCP tidak siap.

## Pembaruan

1. Hentikan worker dengan Ctrl+C. Job berjalan dikembalikan ke antrean dengan checkpoint tetap.
2. Hentikan server dengan Ctrl+C (graceful 25 detik).
3. `git pull`, lalu `pip install -r requirements.txt` (dan file requirements opsional yang dipakai).
4. `scripts\migrate.bat`, lalu `manage.py db-check`.
5. Jalankan server dan worker, lalu `healthcheck.py`.

`scripts\stop-all.bat` mematikan proses secara paksa. Pakai hanya bila Ctrl+C tidak memungkinkan. Job yang terputus akan dipulihkan reaper worker berikutnya.

## Pindah database

Untuk memindahkan skema `mcp` ke database lain (misalnya dari database Dashboard ke database sendiri), ikuti [latihan MIG-04](planning/MIG-04-DRILL.md): hentikan server dan worker, jalankan `scripts\drill_restore.py`, pastikan rekonsiliasi tanpa selisih, lalu arahkan `DATABASE_URL` dan `MIGRATION_DATABASE_URL` ke target. Database asal dipertahankan sebagai jalur rollback sampai operasi stabil.

## Belum tersedia

- File PID dan `update.bat`. Langkah pembaruan di atas dijalankan manual.
- Image Docker.
- Endpoint metrik untuk proses worker. Pantau job lewat tabel `mcp.jobs` (lihat [operasional](operations.md#monitoring)).
