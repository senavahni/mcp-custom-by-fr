# Lanjutan pekerjaan stabilitas (per 2026-12-17)

Branch `feature/mcp-independent-release`, commit terakhir `e5a7d2e`, CI hijau.

## Sudah selesai

- Kualitas: CI GitHub Actions dengan coverage minimal 80% (suite penuh lokal 90%) dan `pip-audit`.
- Deteksi gangguan: `/health/ready` dengan status `ok`/`degraded`/`down` (cek worker, outbox, Gateway, Dashboard), endpoint metrik worker, peringatan `ops_watch`.
- Operasi: file PID, stop graceful (`stop-all.bat`), `update.bat`, `/admin/usage`, `/admin/savings`, `/admin/runs/{id}`.
- Keamanan: SSRF guard dengan alamat terkunci, masking email ke LLM, `SOCIAL_PRIVACY_MODE=strict`, rotasi key dengan masa tumpang (`rotate-client --overlap-hours`), suite red-team 15 payload (`documentation/eval/prompt-injection.md`).
- Performa: `scripts/bench_tools.py` (`documentation/eval/performance.md`).

## Bisa dikerjakan berikutnya di repo ini

1. Buat `test_supervisor_times_out_silent_run` tahan beban. Tes ini sekali gagal saat suite penuh, tetapi lulus 3 kali saat dijalankan sendiri, jadi kemungkinan besar masalah timing.
2. Sisa TASK-25:
   - ACL folder `browser_profiles/`.
   - Atribut `id` pada `untrusted_content`.
   - `CRAWL_ALLOWED_HOURS`.
   - Log teks sosmed dipotong 100 karakter.
   - Dokumen kebijakan scraping.
   - Laporan security review.
3. Suite red-team untuk profil `researcher` (toolset `web`).
4. Uji ulang red-team dan eval token dengan model sungguhan, setelah key Gateway llm-genai valid.

## Butuh pihak lain atau keputusan

- **Key Gateway llm-genai valid**: key sekarang ditolak (401). Ini syarat untuk eval token TASK-26 dan red-team dengan model sungguhan; lihat `documentation/handoff/llm-genai.md`.
- **Keputusan `data_export`**: perlu diputuskan apakah dibatasi hanya untuk admin.
- **Kontrak Intel 1.3**: perlu diputuskan repo mana yang jadi acuan; lihat `documentation/contract-report.md`.
- **Repo Dashboard**: endpoint API pengganti baca tabel langsung, serta E2E UC-01, UC-03, UC-04; lihat `documentation/handoff/marketingdashboardjtp.md`.
