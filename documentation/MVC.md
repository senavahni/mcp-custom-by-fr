# MVC — MCP Marketing

MCP memakai Model–View–Controller sebagai peta tanggung jawab. Server dan worker berjalan sebagai proses terpisah.

| Lapisan | Tanggung jawab dan lokasi |
|---|---|
| Model | Skema Pydantic di `mcp_marketing/schemas/` menentukan bentuk kontrak. Model SQLAlchemy di `mcp_marketing/models/` dan migrasi Alembic mengelola penyimpanan MCP. Model Dashboard yang dibaca langsung adalah dependensi integrasi lama. |
| View | Klien menerima skema tool, hasil terstruktur, ringkasan, handle, atau status job. MCP juga punya Admin Console lokal untuk konfigurasi. UI workflow marketing dimiliki Dashboard. |
| Controller | Endpoint MCP dan registry di `mcp_marketing/server/` menerima, mengotorisasi, dan menjalankan panggilan. Handler di `mcp_marketing/tools/` menerjemahkan input ke operasi layanan. |
| Service dan worker | `mcp_marketing/services/` menangani agent, pengetahuan, kolektor, dan klien integrasi. `mcp_marketing/worker/` menjalankan pekerjaan asinkron. |

Alur utama adalah klien → controller MCP → handler tool → service atau antrean → respons atau event. Skill memberi instruksi kepada agent yang memakainya. Tool menjalankan operasi dengan kontrak input/output dan kebijakan akses server.

Lihat [arsitektur runtime](ARCHITECTURE.md), [SRS](SRS.md), dan [ADR](adr/README.md).
