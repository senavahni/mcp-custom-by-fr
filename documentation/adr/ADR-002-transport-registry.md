# ADR-002 — Transport MCP dan registry tool

**Status** · Tercatat dari implementasi

## Konteks

Klien eksternal dan Dashboard memakai daftar tool yang dapat berubah sesuai akses.

## Keputusan

Gunakan FastMCP Streamable HTTP dan registry Python dengan skema input/output serta visibilitas berdasarkan toolset.

## Konsekuensi

Tool dapat berkembang tanpa endpoint HTTP per operasi. Perubahan nama atau skema membutuhkan evaluasi kompatibilitas.

[Dokumen terkait](../MCP_SPEC.md)
