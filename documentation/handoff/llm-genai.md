# Catatan untuk repo llm-genai

Yang dibutuhkan MCP dari Gateway llm-genai, baik pada mode terintegrasi maupun standalone (`STANDALONE_GATEWAY=true`).

## 1. Key project untuk MCP (memblokir)

Key di `LLM_GATEWAY_API_KEY` pada `.env` MCP saat ini ditolak Gateway (`401 Invalid API key` pada `GET /v1/models`, 2026-12-17).

- Buat project `mcp-marketing` beserta key-nya, lalu atur kuota harian.
- Isi key ke `LLM_GATEWAY_API_KEY` di `.env` MCP.
- Verifikasi dari repo MCP: `python scripts/smoke_gateway.py`, lalu panggil `gateway_models` dan `gateway_chat` dengan klien bertoolset `gateway`.

## 2. Route dan model yang harus diizinkan untuk key itu

| Kebutuhan MCP | Nilai default di MCP | Dipakai untuk |
|---|---|---|
| `LLM_ROUTE_FAST` | `fast` | Ringkasan, mode ringan agen |
| `LLM_ROUTE_SMART` | `smart` | Loop agen, analisis |
| `LLM_ROUTE_EMBED` | `embed-default` | Embedding knowledge base. Dimensinya harus sama dengan `EMBED_DIM` MCP (default 1536; route `embed-local` untuk 1024 dimensi) |
| Model spesifik | ID dari `GET /v1/models` | `gateway_chat` mengirim ID model sebagai route override; profil agen bisa memilih route atau model sendiri |

Endpoint OpenAI-compatible yang dipakai: `GET /v1/models`, chat completions, dan embeddings.

## 3. Provider

Saat pengecekan, hanya `openai` dan `openrouter` yang aktif (30 model, 9 route). `anthropic` dan `gemini` mati karena key provider kosong, sedangkan `llamacpp` dan `openvino` dimatikan di DB. Isi key provider bila MCP perlu model dari provider tersebut.

## 4. API admin yang dipakai MCP

Untuk key per agen (`manage.py gateway-keys`, tool `intel_llm_key_rotate`) dan atribusi biaya. MCP memanggilnya dengan `LLM_GATEWAY_ADMIN_KEY`:

- `GET /admin/projects`, `POST /admin/projects`
- `POST /admin/projects/{id}/keys`, `POST /admin/keys/{id}/revoke`
- `PUT /admin/projects/{id}/quotas`
- `GET /admin/usage` (atribusi per agen dan tahap job)

Pertahankan kompatibilitas endpoint ini, atau beri tahu bila bentuknya berubah agar `mcp_marketing/services/llm/gateway_admin.py` ikut disesuaikan.
