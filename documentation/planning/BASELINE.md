# Baseline integrasi MCP

Basis kode: 23c8a96. Instalasi lokal Dashboard memakai PostgreSQL 18.6 dengan revisi MCP 0004_llm_credentials. Ekstensi vector belum aktif pada database tersebut. Head kode adalah 0008_knowledge_assets. Pertahankan database asal selama latihan migrasi.

| Jalur | Kontrak yang perlu dipertahankan | Pemeriksaan |
|---|---|---|
| Dashboard ke MCP | Streamable HTTP, key sistem, pm dan intel sesuai identitas | Initialize, list, dispatch, estimate, cancel dan polling |
| MCP ke Dashboard | Agent API, Service API, urutan dan tanda tangan webhook | Fixture Zod, replay/idempotensi, pembatalan dan restart |
| MCP ke PostgreSQL | Data MCP di skema mcp, grant baca Dashboard di public | scripts/sql/bootstrap.sql dan manage.py db-check |
| MCP ke Gateway | URL v1, key sesuai agen, katalog, route chat dan embedding | smoke_gateway.py dan pengujian gateway_client |
| Worker ke PostgreSQL | Job, heartbeat, jadwal, hasil dan outbox | Pengujian integrasi queue dan outbox |

Pada checkout ini pengujian pytest dengan marker contract berhasil terhadap build Dashboard tetangga. Pemeriksaan itu meliputi validator fixture 1.0. Verifikasi ulang 2026-12-17 menambah Intel 1.2 (identik) dan Intel 1.3 (drift dua arah, lihat laporan kontrak). Seluruh integration test (164) lulus pada mode terintegrasi setelah perubahan standalone. Gunakan laporan kontrak untuk daftar E2E yang memerlukan aplikasi nyata.
