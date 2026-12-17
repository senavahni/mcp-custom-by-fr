# Laporan Kontrak Dashboard (contract 1.0) — 2026-11-03

## Sudah diverifikasi

| Pemeriksaan | Cara | Hasil |
|---|---|---|
| Payload webhook & output tool vs Zod Dashboard | `tests/contract/validate_with_zod.cjs` memuat `mcp.schema.js` + `block.schema.js` dari build `dist/` Dashboard | 28/28 fixture sesuai (8 event valid lolos, 15 invalid ditolak, 5 output tool) |
| Validator Python setara Zod | `tests/unit/test_contract.py::test_fixture_python_validator_agrees` | 28/28 |
| Signature webhook | vektor uji dihitung `signMcpPayload()` Dashboard | identik |
| Transport MCP | klien SDK resmi mode `legacy` (handshake lama, dipakai SDK TS Dashboard) & `auto` | `initialize`, `tools/list`, `tools/call`, `structuredContent`, `isError` OK |
| Dashboard key melihat tool | `tools/list` dengan `MCP_SERVER_API_KEY` | tepat 5 tool `pm_*` |
| Siklus run (Dashboard palsu) | `tests/integration/test_agent.py`, `test_outbox.py` | dispatch idempoten, urutan event, cancel ≤ 5 s tanpa webhook lanjutan, 409 → discard, resume setelah restart, timeout run |

Fixture dibangkitkan ulang dengan `python scripts/export_contract_fixtures.py`.

## Verifikasi ulang lintas repo — 2026-12-17

Jalankan `pytest -m contract` dengan repo Dashboard bersebelahan dan build `backend/dist` tersedia. Build Dashboard yang dipakai bertanggal 2026-11-30.

| Kontrak | Pemeriksaan | Hasil |
|---|---|---|
| 1.0 (`pm`) | `test_contract.py::test_fixtures_accepted_by_dashboard_zod` | Lulus |
| Intel 1.2 | `test_contract_cross_repo.py::test_intel_12_fixtures_identical_to_dashboard`. Dashboard menguji salinan yang sama di `backend/test/contract/intel-fixtures.spec.ts` | `SHA256SUMS` identik |
| Intel 1.3, fixture MCP ke Zod Dashboard | `tests/contract/validate_v13_with_zod.cjs` | **26 dari 56 tidak cocok** (xfail) |
| Intel 1.3, fixture Dashboard ke Pydantic MCP | `test_v13_dashboard_fixtures_match_mcp_pydantic` | **19 dari 28 yang punya padanan tidak cocok** (xfail) |

Kedua repo membangkitkan fixture 1.3 sendiri: MCP 56 berkas, Dashboard 115 berkas, dengan `SHA256SUMS` berbeda. Test Dashboard hanya memeriksa checksum terhadap salinannya sendiri, sehingga drift tidak terdeteksi. Perbedaan bentuknya:

| Bagian | MCP (`schemas/intel_v13.py`) | Dashboard (`intel-1.3.schema.ts`) |
|---|---|---|
| Input create/estimate | `params` berisi `kind`, langsung di input | `spec: {kind, title, params, llm_assist, budget_usd, agents}` |
| Estimate | `seconds`, tanpa `kind` | `kind`, `duration_seconds`, `llm.by_stage`, `external` |
| Envelope event 1.3 | membawa `workspace_id` | `workspace_id` tidak dikenal |
| Job view | tanpa `llm_assist` | membawa `llm_assist` |
| Job view invalid | status tidak dikenal dan `paused` tanpa info ditolak | keduanya diterima |

Pilih satu sumber kebenaran, selaraskan schema sisi lain, lalu bangkitkan satu set fixture dan salin byte yang sama ke kedua repo. Kedua test xfail di atas memakai `strict=True`: setelah keduanya lulus, pytest gagal dengan XPASS sebagai tanda penanda xfail harus dicabut.

## Belum diverifikasi (butuh sistem nyata)

| Pemeriksaan | Langkah |
|---|---|
| E2E UC-01/UC-03/UC-04 dengan Dashboard & Gateway lokal | bootstrap DB + `.env` (README), jalankan Gateway, Dashboard (`MCP_SERVER_URL=http://localhost:4100/mcp`), `scripts\start-all.bat`, assign task ke Agent Strategist |
| Contract test 1.0 di repo Dashboard | Dashboard sudah punya test Intel 1.2 dan 1.3, tetapi belum untuk kontrak 1.0 `pm`. Salin `documentation/dashboard-pr/mcp-fixtures.spec.ts` dan folder fixture ke `backend/test/contract/` |
| Token run UC-01 ≤ 40.000 | lihat `mcp.runs.tokens_used` setelah UC-01 nyata |
