# TASKS — MCP Marketing

| Kelompok | Status dan rujukan |
|---|---|
| TASK-01–10 | Fondasi server, Gateway client, worker, dan runtime agent tercatat di [changelog](../CHANGELOG.md). |
| TASK-11–20 | Service API, template, task, kolektor, database, KB, dan sentimen punya implementasi. Ikuti [task rinci](tasks/README.md) dan [laporan kontrak](contract-report.md) untuk verifikasi yang masih terbuka. TASK-11 melibatkan repo Dashboard. |
| TASK-21–23 | Lanjutkan laporan analisis pasar, campaign, dan strategi. Pipeline Intel sudah memberi sebagian fondasi riset. |
| TASK-24–27 | Lengkapi bukti observability, security review, UAT, evaluasi token, dan go-live. |
| MCP-V1 | [Roadmap v1.0.0](v1.0.0/TASKS.md) berisi perluasan produk lintas repo. |

## Backlog migrasi

| ID | Pekerjaan | Kriteria selesai |
|---|---|---|
| MIG-01 | Rekam baseline integrasi yang sedang berjalan dan inventaris baca DB Dashboard, kontrak, konfigurasi, job, dan webhook. | Fixture dan smoke test merekam alur inti serta versi yang diuji. |
| MIG-02 | Pisahkan adapter Dashboard dan Gateway dari core serta sediakan mode standalone. | MCP dapat boot, discovery, dan menjalankan tool mandiri tanpa kedua integrasi. Kontrak lama tetap lulus. |
| MIG-03 | Rapikan cara menambah tool dan skill. | Satu contoh tool dan satu contoh skill mengikuti [workflow ekstensi](dev-guide-tools.md) yang diperbarui dan lolos uji akses. |
| MIG-04 | Pindahkan data MCP ke database sendiri dan ganti pembacaan Dashboard dengan API yang sesuai. | Restore, rekonsiliasi, uji scope, dan rollback diuji di staging sebelum cutover. |
| MIG-05 | Rilis bertahap dan pensiunkan jalur lama setelah masa observasi. | Jalur standalone dan terintegrasi lulus smoke test serta E2E. Rollback tersedia selama transisi. |

Status 2026-12-17:

| ID | Status | Bukti dan sisa |
|---|---|---|
| MIG-01 | Selesai | [Baseline](planning/BASELINE.md), uji kontrak lintas repo. Drift kontrak Intel 1.3 tercatat di [laporan kontrak](contract-report.md) |
| MIG-02 | Selesai | `STANDALONE=true`, `tests/integration/test_standalone.py`, smoke SDK Dashboard |
| MIG-03 | Selesai | [Panduan tool](dev-guide-tools.md), skill [mcp-add-tool](skills/mcp-add-tool/SKILL.md), uji akses toolset `gateway` |
| MIG-04 | Sebagian | Latihan restore lulus ([MIG-04-DRILL](planning/MIG-04-DRILL.md), `scripts/drill_restore.py`). Menunggu API baca Dashboard ([DASHBOARD-READ-API](planning/DASHBOARD-READ-API.md)) dan latihan di staging |
| MIG-05 | Belum | Butuh E2E dengan Dashboard dan Gateway nyata serta masa observasi. Panduan rilis: [deployment](deployment.md) |

Dependensi utama adalah MIG-01 → MIG-02 → MIG-04 → MIG-05. MIG-03 bisa mulai setelah baseline tersedia. Lihat [rencana migrasi](planning/MIGRATION.md) dan [SRS](SRS.md).
