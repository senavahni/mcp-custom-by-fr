# Menghubungkan aplikasi ke MCP

Panduan untuk proyek yang ingin memakai MCP Marketing sebagai klien, misalnya Marketing Dashboard, aplikasi internal lain, atau asisten seperti Claude Desktop dan Cursor.

## 1. Minta key klien

Operator MCP membuat key per aplikasi dengan toolset seminimal mungkin:

```bat
scripts\conda-run.bat python scripts\manage.py create-client --name <aplikasi> --toolsets toolbox,job
```

Key tampil sekali. Simpan sebagai secret di aplikasi, jangan di repo. Rotasi dengan `manage.py rotate-client <nama>`; key lama langsung tidak berlaku. Tambahkan `--overlap-hours 24` supaya key lama tetap diterima 24 jam selagi aplikasi mengganti key (maksimal 168 jam). Pencabutan (`revoke-client`) efektif dalam ≤ 60 detik.

| Toolset | Isi | Tersedia pada |
|---|---|---|
| `toolbox` | `toolbox_list`: daftar tool yang boleh dipakai key ini | Semua mode |
| `job` | Status, tunggu, batal, dan daftar job | Semua mode |
| `data` | Baca, agregasi, dan export data besar lewat handle | Semua mode |
| `gateway` | `gateway_models`, `gateway_chat`: model dari llm-genai | Standalone dengan `STANDALONE_GATEWAY=true`, atau terintegrasi |
| `task`, `tpl`, `db`, `kb`, `kn`, `web`, `social`, `trends`, `analysis` | Data project Dashboard, kolektor, dan analisis | Hanya terintegrasi |

Klien yang terikat ke satu workspace (`--workspace-id`) hanya melihat data workspace itu. Resource di luar workspace dijawab `NOT_FOUND`.

## 2. Hubungkan transport

MCP memakai Streamable HTTP di `http://<host>:4100/mcp` dengan header `Authorization: Bearer <key>`. Contoh dengan SDK TypeScript resmi:

```ts
import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StreamableHTTPClientTransport } from '@modelcontextprotocol/sdk/client/streamableHttp.js';

const client = new Client({ name: 'aplikasi-saya', version: '1.0' });
await client.connect(
  new StreamableHTTPClientTransport(new URL(process.env.MCP_SERVER_URL!), {
    requestInit: { headers: { Authorization: `Bearer ${process.env.MCP_API_KEY}` } },
  }),
);
const { tools } = await client.listTools();
```

Untuk klien desktop, isi URL dan header yang sama di konfigurasi server MCP aplikasi tersebut.

## 3. Pakai tool

1. Panggil `toolbox_list` untuk melihat toolset dan tool yang tersedia bagi key ini, lalu muat schema tool yang diperlukan dari `tools/list`.
2. Error tool dikembalikan dengan `isError: true` dan `structuredContent.code`, misalnya `FORBIDDEN` (toolset tidak diberikan atau tidak aktif pada mode ini), `VALIDATION_ERROR` (daftar field ada di `details.fields`), `NOT_FOUND`, `RATE_LIMITED`.
3. Data besar dikembalikan sebagai `handle`. Ambil isinya bertahap dengan `data_get` atau hitung ringkasannya dengan `data_aggregate`.
4. Pekerjaan panjang mengembalikan `job_id`. Pantau dengan `job_status` atau `job_wait`, batalkan dengan `job_cancel`.

## 4. Uji koneksi

- `GET /health/ready` harus 200 dengan `"status":"ok"`.
- Dari repo MCP: `node scripts/smoke_dashboard.cjs <path backend Dashboard>` dengan `MCP_SMOKE_URL` dan `MCP_SMOKE_KEY` menguji discovery dan `job_list` memakai library klien Dashboard.
- Pastikan key tanpa toolset yang diminta mendapat `FORBIDDEN`. Pola ujinya ada di `tests/integration/test_standalone.py`.

## Integrasi Dashboard (mode terintegrasi)

Dashboard tidak memakai key klien biasa. Isi `.env` Dashboard dengan `MCP_SERVER_URL`, `MCP_SERVER_API_KEY`, `MCP_WEBHOOK_SECRET`, dan `MCP_SERVICE_TOKEN` yang sama dengan `.env` MCP. Key sistem ini melihat tepat lima tool `pm_*`; hasil kerja agen dikirim balik lewat webhook bertanda tangan dan Service API. Kontraknya ada di [MCP_SPEC](MCP_SPEC.md) dan [laporan kontrak](contract-report.md).
