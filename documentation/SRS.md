# SRS — MCP Marketing

Persyaratan berikut melengkapi [PRD](PRD.md). Detail payload dan kesalahan ada di [MCP Spec](MCP_SPEC.md). Status merujuk pada bukti di repo dan catatan pengujian yang tersedia.

| ID | Persyaratan dan kriteria verifikasi | Status |
|---|---|---|
| MCP-SRS-01 | Klien yang berwenang dapat menjalankan discovery dan memanggil tool melalui Streamable HTTP. Tool di luar scope tidak dapat dipanggil. | Implementasi tersedia. |
| MCP-SRS-02 | Tool memvalidasi input dan output. Hasil besar diambil melalui handle. Job panjang mengembalikan ID untuk cek status atau pembatalan. | Implementasi tersedia. |
| MCP-SRS-03 | Agent menjalankan tool sesuai profil dan budget. Panggilan model melalui Gateway. Agent mengirim progres dan hasil lewat kontrak Dashboard. | Implementasi tersedia. E2E produksi perlu bukti. |
| MCP-SRS-04 | Task, template, KB, dan riset memvalidasi scope resource sesuai kontrak. Uji negatif harus menolak akses lintas workspace dan akses handle milik klien lain. | Kontrol tersedia. Cakupan uji lintas fitur perlu diaudit. |
| MCP-SRS-05 | Collector, sentimen, dan riset menghasilkan job atau hasil terstruktur, dengan status sumber serta kegagalan eksplisit. | Implementasi tersedia. Verifikasi provider live masih terbuka. |
| MCP-SRS-06 | Server dan worker menyediakan readiness, log terstruktur, dan metrics. Restart mempertahankan job dan outbox yang masih dapat dilanjutkan sesuai kebijakan retry. | Implementasi tersedia. Uji go-live masih terbuka. |
| MCP-SRS-07 | MCP lulus smoke test boot, discovery, tool mandiri, dan job dengan database MCP sendiri serta tanpa Dashboard dan Gateway. Tool yang membutuhkan integrasi melaporkan dependensi yang belum tersedia. | Target migrasi. |
| MCP-SRS-08 | Dashboard dan Gateway diakses melalui kontrak berversi. Jalur lama tetap lulus contract test selama transisi. Pembacaan tabel privat Dashboard dihentikan setelah jalur pengganti lulus. | Target migrasi. |
| MCP-SRS-09 | Developer dapat menambah satu tool dari template, mengatur scope dan kebijakan, lalu mengujinya lewat endpoint normal. Skill bisa diperbarui dengan izin tool yang tetap dikontrol server. | Target migrasi. |
| MCP-SRS-10 | Tool laporan pasar, campaign, dan strategi menghasilkan artefak sesuai skema yang dapat ditinjau. Publikasi memerlukan izin dan hasil yang dapat diaudit. | Backlog TASK-21–23. |

Bukti dan prosedur rilis ada di [laporan kontrak](contract-report.md), [QA](tasks/TASK-26-testing-qa-eval.md), dan [operasional](operations.md). Urutan pengerjaan ada di [TASKS](TASKS.md).
