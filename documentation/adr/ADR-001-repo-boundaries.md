# ADR-001 — Batas kepemilikan tiga repo

**Status** · Target migrasi

## Konteks

MCP aktif terhubung ke Dashboard dan Gateway. Rilis independen perlu batas data dan operasi yang jelas.

## Keputusan

Dashboard memiliki UI, pengguna, workspace, dan task. MCP memiliki registry, agent runtime, job, hasil riset, serta KB. Gateway memiliki routing model, provider, kuota, dan pemakaian LLM. Integrasi memakai kontrak berversi dan konfigurasi terpisah.

## Konsekuensi

Fitur gabungan tetap membutuhkan layanan yang relevan. Uji per repo memakai fixture atau adapter palsu. Lakukan verifikasi kontrak sebelum cutover.

[Dokumen terkait](../planning/MIGRATION.md)
