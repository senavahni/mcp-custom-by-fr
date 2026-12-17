---
name: mcp-add-tool
description: Add or change an MCP tool in this repo (schema, toolset, scope, write policy, standalone flags) and prove the access rules with tests. Use when asked to create a new tool, expose an operation to MCP clients, or give a client access to a capability.
---

# Menambah tool MCP

## Kapan dipakai

Permintaan berupa "buat tool baru", "ekspos operasi X ke klien MCP", atau "beri proyek Y akses ke kemampuan Z". Untuk perubahan profil agen Dashboard, pakai `documentation/agents.md`.

## Langkah

1. **Tentukan pemanggil dan toolset.** Pakai toolset yang ada bila maknanya sama. Toolset baru butuh entri di `TOOLSET_DESCRIPTIONS` (`mcp_marketing/server/visibility.py`). Klien hanya melihat toolset yang diberikan lewat `manage.py create-client --toolsets`.
2. **Tulis modul di `mcp_marketing/tools/<nama>.py`.** Input turunan `ToolInput` atau `ReadInput`, output model Pydantic. Nama `<toolset>_<kata kerja>`, `summary` ≤ 80 karakter, `description` ≤ 300 karakter dalam bahasa Inggris.
3. **Tetapkan kebijakan di `@tool`.**
   - Menulis data: `writes=True` (tidak di-cache, berurutan di agent runtime).
   - Hanya admin: `admin_only=True`.
   - Bisa berjalan dengan database MCP saja: `standalone=True`. Butuh model llm-genai: tambahkan `requires_gateway=True`.
   - Pekerjaan > 25 detik: enqueue job dan `returns_job=True`.
4. **Batasi data per project.** Ambil workspace pemanggil dengan `workspace_scope(ctx)` (`mcp_marketing/tools/_scope.py`). Resource di luar scope dijawab `NotFound`, bukan `Forbidden`, supaya ID milik pihak lain tidak bisa ditebak.
5. **Daftarkan modul** di `TOOL_MODULES` (`mcp_marketing/tools/__init__.py`).
6. **Uji akses.** Minimal: klien dengan toolset berhasil, klien tanpa toolset mendapat `FORBIDDEN`, dan tool tersembunyi saat integrasi yang dibutuhkan mati. Template: `tests/integration/test_standalone.py::test_gateway_tools_only_when_enabled_and_granted`. Tambahkan unit test untuk sukses, validasi gagal, dan error upstream.

## Pemeriksaan hasil

```bat
scripts\check.bat
scripts\test.bat -m integration tests/integration/test_standalone.py
```

`check.bat` harus berakhir `CHECK OK`. Integration test butuh `TEST_ADMIN_DATABASE_URL`. Contoh lengkap tool standalone ada di `mcp_marketing/tools/gateway.py`.
