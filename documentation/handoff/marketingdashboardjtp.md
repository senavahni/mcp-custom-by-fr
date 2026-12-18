# Catatan untuk repo marketingdashboardjtp

Pekerjaan di repo Dashboard yang dibutuhkan agar MCP bisa berdiri sendiri dan tetap terhubung dengan Dashboard. Diurutkan dari yang paling memblokir.

## 1. Selaraskan kontrak Intel 1.3 (memblokir integrasi 1.3)

Fixture 1.3 MCP dan Dashboard dibangkitkan terpisah dan saling menolak: 26 dari 56 fixture MCP ditolak Zod Dashboard, 19 dari 28 fixture Dashboard yang punya padanan ditolak Pydantic MCP. Rincian bentuk yang berbeda ada di `documentation/contract-report.md` (bagian "Verifikasi ulang lintas repo") di repo MCP.

- Putuskan bersama satu sumber kebenaran untuk bentuk `spec`/`params`, estimate, envelope event (`workspace_id`), dan `job_view.llm_assist`.
- Bangkitkan satu set fixture, salin byte yang sama ke `contracts/1.3/` di kedua repo, dan pastikan `SHA256SUMS` identik.
- Test `intel-1.3-fixtures.spec.ts` menyebut fixture "identik dengan repo MCP", tetapi hanya membandingkan dengan salinannya sendiri. Tambahkan pembanding ke checksum dari repo MCP, misalnya saat CI.
- Di repo MCP, `pytest -m contract` akan memberi XPASS setelah selaras. Itu tanda penanda xfail di `tests/unit/test_contract_cross_repo.py` dicabut.

## 2. API baca untuk MCP (MIG-04)

Spesifikasi lengkap: `documentation/planning/DASHBOARD-READ-API.md` di repo MCP. Ringkasnya:

- Endpoint baru di Service API `/mcp-api/`: `GET projects/{id}`, `GET tasks/{id}` (dengan `ancestor_ids`), `GET tasks/{id}/subtasks`, `GET tasks/{id}/blocks`, `GET projects/{id}/blocks`, `GET tasks/{id}/comments`, `GET workspaces/{ws}`, `GET workspaces/{ws}/members`, `GET workspaces/{ws}/agents`, `GET workspaces/{ws}/activity`.
- Lengkapi `GET projects/{id}/tasks` dengan filter `status[]`, `parent_task_id`, `due_before`, `tag`, `assignee`, `unassigned`, dan nama assignee pada setiap item.
- Resource di luar workspace dijawab 404. Baris terhapus tidak dikembalikan. Email dan password hash tidak pernah dikirim. Daftar memakai cursor `{items, next_cursor, total_estimate}`.
- Setelah MCP beralih ke API, grant SELECT ke skema `public` untuk role `mcp_app` bisa dicabut.

## 3. Contract test kontrak 1.0 (`pm`)

Dashboard sudah menguji Intel 1.2 dan 1.3, tetapi belum kontrak 1.0. Salin `documentation/dashboard-pr/mcp-fixtures.spec.ts` dan folder `tests/contract/fixtures/` dari repo MCP ke `backend/test/contract/`.

## 4. Konfigurasi koneksi ke MCP

- Mode terintegrasi (fitur agen penuh, toolset `pm` dan `intel`): `MCP_SERVER_URL=http://<host>:4100/mcp` dan `MCP_SERVER_API_KEY` sama dengan nilai di `.env` MCP.
- Mode standalone tidak menerima key sistem dan tidak menyediakan `pm`/`intel`. Bila Dashboard hanya perlu tool umum, pakai key klien dari `python scripts/manage.py create-client --name marketing-dashboard --toolsets toolbox,job,...`.
- `data_export` sejak 2026-12-18 hanya untuk klien admin (F-02). Klien non-admin tidak melihatnya di `tools/list` dan mendapat `FORBIDDEN`. Zod Dashboard punya `dataExportSchema` di kontrak 1.3; bila Dashboard memang perlu ekspor, minta key klien admin terpisah atau ambil data lewat `data_get`.
- Smoke test dari build Dashboard: `node scripts/smoke_dashboard.cjs <path backend>` di repo MCP dengan `MCP_SMOKE_URL` dan `MCP_SMOKE_KEY`.

## 5. Rotasi webhook secret

Terima tanda tangan dengan `MCP_WEBHOOK_SECRET` maupun `MCP_WEBHOOK_SECRET_PREVIOUS` selama masa transisi, agar secret bisa diganti tanpa menghentikan penerimaan event.

## 6. E2E dengan sistem nyata

Jalankan UC-01, UC-03, dan UC-04 dengan Dashboard, MCP (`scripts\start-all.bat`), dan llm-genai menyala. Assign task ke Agent Strategist, periksa dispatch, callback, pembatalan, dan pemulihan setelah restart MCP. Catat `mcp.runs.tokens_used` untuk target UC-01 ≤ 40.000 token, lalu isi hasilnya di `documentation/contract-report.md` repo MCP.
