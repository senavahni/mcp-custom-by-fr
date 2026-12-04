# ADR-004 — Database MCP dan akses data Dashboard

**Status** · Baseline dan target

## Konteks

MCP menyimpan data di schema mcp dan masih membaca sebagian tabel Dashboard.

## Keputusan

Baseline memakai Alembic untuk schema MCP dan grant baca Dashboard. Target migrasi memakai database MCP sendiri dan API Dashboard untuk data yang dimiliki Dashboard.

## Konsekuensi

Pemisahan membutuhkan inventaris query, kontrak pengganti, rekonsiliasi data, serta rollback.

[Dokumen terkait](../DATABASE.md)
