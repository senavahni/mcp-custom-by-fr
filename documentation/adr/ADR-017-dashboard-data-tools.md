# ADR-017 — Akses data terstruktur dan SQL baca

**Status** · Tercatat dari implementasi

## Konteks

Tool data Dashboard perlu mendukung query ad hoc dengan scope dan kolom terbatas.

## Keputusan

Gunakan registry entitas dan filter terstruktur. Alihkan mutasi entitas inti ke task atau template tool. Batasi SQL bebas ke admin, validasi pernyataan, dan jalankan dalam transaksi read-only.

## Konsekuensi

Saat integrasi data dipisah, petakan entitas dan operasi ke API atau simpanan MCP sesuai pemiliknya.

[Dokumen terkait](../tasks/TASK-18-database-crud-tools.md)
