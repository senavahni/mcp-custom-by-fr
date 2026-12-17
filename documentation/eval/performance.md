# Uji performa ringan (TASK-26 §Performa)

Alat: `scripts/bench_tools.py` (HTTP, untuk server yang berjalan) dan `tests/integration/test_bench_tools.py` (dijalankan di CI dengan batas longgar).

## Hasil lokal, 2026-12-17

Mesin: Intel Core Ultra 5 225, Python 3.11.17, PostgreSQL lokal, server uji in-process (satu proses uvicorn).

| Ukuran | Target NFR-03 | Hasil | Status |
|---|---|---|---|
| Overhead pipeline `toolbox_ping`, 100 panggilan berurutan | p95 < 100 ms | p50 0,9 ms, p95 2,6 ms | lulus |
| `data_get` atas handle 10.000 baris (filter `score >= 50`, urut menurun, 20 baris), 20 panggilan | p95 < 300 ms | p50 11 ms, p95 14 ms | lulus |
| 80 panggilan `toolbox_ping` dari 4 klien, 20 bersamaan, lewat HTTP | tanpa error | 0 error | lulus |

Latensi HTTP sisi klien pada uji paralel (p50 387 ms, p95 1.320 ms) **bukan** ukuran overhead pipeline. Angka itu mencakup antrean 20 panggilan di 4 sesi MCP dan satu proses uvicorn di mesin yang sama dengan PostgreSQL. Untuk latensi per tool di server, pakai `mcp_tool_duration_seconds` di `/metrics`.

## Batas di CI

CI memakai batas 250 ms (pipeline) dan 600 ms (`data_get`) supaya tidak gagal karena runner lambat. Batas ini hanya pengaman regresi besar; target rilis tetap angka NFR-03 di atas.

## Menjalankan terhadap server sungguhan

```bat
set MCP_BENCH_KEYS=mcpk_...,mcpk_...,mcpk_...,mcpk_...
python scripts/bench_tools.py --url http://127.0.0.1:4100/mcp --tool toolbox_ping --calls 200 --concurrency 20 --max-p95-ms 500
```

Key dibaca dari env, bukan argumen. Exit 1 bila ada error atau p95 melewati `--max-p95-ms`. Untuk `data_get`, buat dulu handle dari tool pencarian, lalu jalankan dengan `--tool data_get --args "{\"handle\": \"h_...\", \"limit\": 20}"`.
