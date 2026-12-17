# Rencana migrasi MCP

**Target:** Dashboard, MCP, dan LLM Gateway dapat dibangun, diuji, dan dirilis secara independen. Fitur lintas repo tetap bertukar data melalui kontrak berversi.

1. **Rekam baseline.** Uji ulang alur Dashboard yang sudah dipakai dan petakan akses tabel bersama, webhook, kredensial, job, serta kontrak Gateway.
2. **Buat batas integrasi.** Letakkan akses Dashboard dan Gateway di adapter yang bisa dinonaktifkan. Buktikan MCP dapat boot dan menjalankan tool mandiri dengan DB MCP.
3. **Rapikan ekstensi.** Standarkan deklarasi tool, scope, kebijakan tulis, dan pengujian. Dokumentasikan skill Codex dan profil agent dengan satu contoh masing-masing.
4. **Pindahkan data dan rilis bertahap.** Ganti pembacaan tabel Dashboard dengan API, pindahkan skema MCP dengan backup/restore teruji, dan cocokkan data serta job/outbox sebelum cutover. Pertahankan opsi rollback sampai operasi stabil.

Rincian pekerjaan ada di [TASKS](../TASKS.md). Bukti baseline ada di [BASELINE](BASELINE.md), latihan standalone dan pemindahan data di [MIG-04-DRILL](MIG-04-DRILL.md). Batas kepemilikan ada di [ADR-001](../adr/ADR-001-repo-boundaries.md).
