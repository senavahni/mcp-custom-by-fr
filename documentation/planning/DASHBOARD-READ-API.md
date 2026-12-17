# Kebutuhan API baca Dashboard untuk MCP (MIG-04)

MCP masih membaca tabel Dashboard langsung lewat SQL pada instalasi terintegrasi. Semua **penulisan** ke Dashboard sudah lewat HTTP: Service API (`/mcp-api/*`), webhook outbox (`agent.*`), dan Agent API. Grant database juga hanya mengizinkan SELECT (`scripts/sql/bootstrap.sql`). Dokumen ini merinci pembacaan yang perlu dipindah ke API agar MCP tidak lagi membutuhkan akses ke skema `public`.

Modul yang masih membaca langsung dikunci oleh `tests/unit/test_dashboard_boundary.py`. Coret modul dari daftar itu setelah pembacaannya pindah ke API.

## Aturan umum

- Basis dan autentikasi sama dengan Service API yang sudah ada: `{DASHBOARD_API_URL}/mcp-api/`, `Authorization: Bearer MCP_SERVICE_TOKEN`, header `X-MCP-Agent-Id`.
- Setiap permintaan membawa workspace. Resource di luar workspace dijawab **404**, bukan 403, agar ID pihak lain tidak bisa ditebak.
- Baris dengan `deleted_at` terisi tidak pernah dikembalikan. Untuk task, project induk yang terhapus juga menyembunyikan task-nya.
- Kolom `users.email` dan `users.password_hash` tidak pernah dikirim.
- Daftar memakai cursor: `limit` (maks 100) dan `cursor`, respons `{items, next_cursor, total_estimate}`. Urutan harus stabil dengan `id` sebagai penentu akhir.

## Endpoint

| # | Endpoint | Status | Field dan perilaku | Dipakai oleh |
|---|---|---|---|---|
| 1 | `GET workspaces/{ws}/projects` | Sudah ada (`ServiceApiClient.list_projects`), belum dipanggil | id, workspace_id, title, description, created_at | `db_query` entitas `projects` |
| 2 | `GET projects/{id}` | Baru | Project yang sama, 404 bila di luar workspace | Cek scope di `kb_*`, `tpl_render`, `task_comment` |
| 3 | `GET projects/{id}/tasks` | Sudah ada (`list_tasks`), belum dipanggil; perlu filter | id, project_id, parent_task_id, depth, title, status, priority, assignee_type, nama assignee (display_name user atau handle agent), start_date, end_date, is_milestone, tags, agent_status, completed_at. Filter: `status[]`, `parent_task_id`, `due_before`, `tag`, `assignee` (cari nama), `unassigned`. Urutan `id` (daftar) atau `depth,title` (sinkron KB) | `task_list`, `task_breakdown`, `db_query` entitas `tasks`, sinkron KB |
| 4 | `GET tasks/{id}` | Baru | Task di atas, plus `ancestor_ids` (rantai `parent_task_id` sampai akar) untuk memastikan task termasuk turunan task run | `task_get`, cek scope sebelum `task_update/move/reschedule/comment`, `tpl_render` (butuh `depth`) |
| 5 | `GET tasks/{id}/subtasks` | Baru | Task anak langsung, urutan `start_date,id` | `task_get` |
| 6 | `GET tasks/{id}/blocks` dan `GET projects/{id}/blocks` | Baru | id, project_id, task_id, parent_block_id, block_type, content_json, plain_text, order_index, version, updated_at. Urutan `order_index,id` | `task_get`, `task_breakdown`, sinkron KB |
| 7 | `GET tasks/{id}/comments?limit=10` | Baru | id, content, author_type, created_at. Urutan terbaru dahulu | `task_get` |
| 8 | `GET workspaces/{ws}` | Baru | id, name, timezone | `db_query` entitas `workspaces` |
| 9 | `GET workspaces/{ws}/members` | Baru | user_id, display_name, role | `db_query` entitas `members` |
| 10 | `GET workspaces/{ws}/agents` | Baru | id, name, handle, mcp_agent_key, is_active | `db_query` entitas `agents` |
| 11 | `GET workspaces/{ws}/activity` | Baru | id, project_id, entity_type, action, actor_type, created_at | `db_query` entitas `activity` |

`db_query` mendukung filter per field yang di-whitelist, pencarian `ilike`, dan pengurutan. Endpoint 1, 3, 8–11 perlu menerima parameter yang setara atau `db_query` dibatasi ke subset yang didukung API. Daftar field dan filter ada di `mcp_marketing/services/db/entities.py`.

## Di luar cakupan API

- `db_sql_readonly` (admin) menjalankan SELECT bebas atas skema `mcp` dan `public`. Setelah migrasi, batasi ke skema `mcp`.
- Otorisasi berbasis workspace klien atau run. MCP tidak memeriksa `workspace_members`, jadi pembatasan per pengguna tetap tanggung jawab Dashboard.
- Model `DashboardAgentRun` tidak dipakai dan bisa dihapus.

## Urutan migrasi di MCP

1. Cek scope (endpoint 2 dan 4). Semua tool tulis bergantung padanya.
2. Sinkron KB (`services/kb/sync.py`, endpoint 3 dan 6).
3. `task_*` dan `tpl_*` (endpoint 3–7).
4. Entitas `db_query` (endpoint 1, 8–11), lalu `services/db/entities.py` dan `query.py`.
5. Cabut grant `public` di `bootstrap.sql`, hapus `models/dashboard.py`, jalankan `scripts/drill_restore.py` dan uji kontrak.
