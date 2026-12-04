# Architecture Decision Records

Tanggal pencatatan 4 Desember 2026. Catatan implementasi merangkum keputusan yang sudah terlihat di repo. Target dan usulan perlu dibuktikan melalui pekerjaan migrasi.

| ADR | Topik | Status |
|---|---|---|
| [ADR-001](ADR-001-repo-boundaries.md) | Batas kepemilikan tiga repo | Target migrasi |
| [ADR-002](ADR-002-transport-registry.md) | Transport MCP dan registry tool | Tercatat dari implementasi |
| [ADR-003](ADR-003-auth-scope.md) | Autentikasi dan scope resource | Tercatat dari implementasi |
| [ADR-004](ADR-004-storage.md) | Database MCP dan akses data Dashboard | Baseline dan target |
| [ADR-005](ADR-005-results-budget.md) | Hasil terstruktur dan efisiensi token | Tercatat dari implementasi |
| [ADR-006](ADR-006-jobs.md) | Antrean job dan worker PostgreSQL | Tercatat dari implementasi |
| [ADR-007](ADR-007-dashboard-contract.md) | Kontrak Dashboard dan webhook | Tercatat dari implementasi |
| [ADR-008](ADR-008-gateway.md) | Routing model dan kredensial Gateway | Tercatat dari implementasi |
| [ADR-009](ADR-009-agent-runtime.md) | Runtime dan profil agent | Tercatat dari implementasi |
| [ADR-010](ADR-010-skills-tools.md) | Jalur penambahan skill dan tool | Usulan |
| [ADR-011](ADR-011-tasks-templates.md) | Task, subtask, dan template | Tercatat dari implementasi |
| [ADR-012](ADR-012-collectors.md) | Adapter web, browser, dan sumber sosial | Tercatat dari implementasi |
| [ADR-013](ADR-013-knowledge.md) | Knowledge base dan aset pengetahuan | Tercatat dari implementasi |
| [ADR-014](ADR-014-intelligence.md) | Sentimen dan pipeline riset Intel | Tercatat dari implementasi |
| [ADR-015](ADR-015-analysis-reports.md) | Laporan pasar, campaign, dan strategi | Usulan |
| [ADR-016](ADR-016-operations.md) | Observability, QA, dan deployment | Baseline dan target |
| [ADR-017](ADR-017-dashboard-data-tools.md) | Akses data terstruktur dan SQL baca | Tercatat dari implementasi |
| [ADR-018](ADR-018-trusted-content.md) | Konten eksternal dan operasi tulis | Tercatat dari implementasi |

## Pemetaan ke task

| Task | ADR |
|---|---|
| 01–04 · Fondasi, konfigurasi, DB, dan server | 001–004, 016 |
| 05–07 · Efisiensi, Gateway, dan job | 005, 006, 008 |
| 08–11 · Integrasi Dashboard dan agent | 007–010 |
| 12–13 · Template dan task | 011 |
| 14–17 · Browser, X, Threads, dan Trends | 012, 018 |
| 18–20 · Akses DB, KB, dan sentimen | 013, 014, 017 |
| 21–23 · Analisis pasar, campaign, dan strategi | 015 |
| 24–27 · Observability, keamanan, QA, dan deployment | 003, 016, 018 |

ADR baru memakai nomor berikutnya dan memuat konteks, keputusan, serta konsekuensi. Jika keputusan berubah, tautkan ADR pengganti dari ADR sebelumnya.
