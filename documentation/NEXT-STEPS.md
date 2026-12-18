# Lanjutan pekerjaan stabilitas (per 2026-12-18)

Branch `feature/mcp-independent-release`.

## Sudah selesai

- Kualitas: CI GitHub Actions dengan coverage minimal 80% (suite penuh lokal 90%) dan `pip-audit`. Tes supervisor yang flaky sudah distabilkan.
- Deteksi gangguan: `/health/ready` (ok/degraded/down), endpoint metrik worker, peringatan `ops_watch`.
- Operasi: file PID, stop graceful, `update.bat`, `/admin/usage`, `/admin/savings`, `/admin/runs/{id}`.
- Keamanan (TASK-25):
  - SSRF guard dengan alamat terkunci dan masking email ke LLM.
  - `SOCIAL_PRIVACY_MODE=strict` dan rotasi key dengan masa tumpang.
  - Pembungkus `untrusted_content` ber-`id`, juga di prompt sentimen, estimate, breakdown, tpl_generate, dan mission_plan.
  - `CRAWL_ALLOWED_HOURS`.
  - Log konten dipotong.
  - `scripts/lock_profiles.py`.
  - `manage.py data-erase`.
  - Red-team strategist (15 payload) dan researcher (6 payload).
- Dokumen: draf kebijakan scraping (`documentation/policy/scraping-privacy.md`) dan draf laporan security review (`documentation/security-review.md`).
- Performa: `scripts/bench_tools.py` (`documentation/eval/performance.md`).

## Bisa dikerjakan berikutnya di repo ini

1. Red-team untuk tool tulis yang belum punya skenario: `tpl_render apply`, `report_publish`, dan `db_*` tulis (profil analyst).
2. Konfirmasi bahwa handle, job, dan report milik klien lain dijawab `NOT_FOUND`, lalu centang butir TASK-25 §2 yang terkait.
3. Eval token TASK-26 dan red-team dengan model sungguhan, setelah key Gateway valid.

## Butuh tindakan atau keputusan

- **F-01**: jalankan `python scripts\lock_profiles.py --apply` di mesin produksi. Di mesin dev, folder `browser_profiles/` masih bisa dibaca Users dan Authenticated Users.
- **F-02**: putuskan apakah `data_export` dibatasi untuk admin saja.
- **Tanda tangan**: reviewer untuk `documentation/security-review.md`, serta manajemen dan legal untuk kebijakan scraping.
- **Key Gateway llm-genai yang valid**: key sekarang masih ditolak (401).
- **Kontrak Intel 1.3**: putuskan repo mana yang jadi acuan.
- **Repo Dashboard**: endpoint API dan E2E, lihat `documentation/handoff/`.
