# Laporan security review MCP Marketing (TASK-25)

Status: **draf untuk reviewer**. Laporan ini disusun dari pemeriksaan kode dan hasil test otomatis. Belum ditandatangani reviewer manusia.

| Item | Nilai |
|---|---|
| Tanggal | 2026-12-18 |
| Branch / commit | `feature/mcp-independent-release`, setelah commit "fix(security): wrap social posts as untrusted_content in sentiment prompts" |
| Cakupan | Repo MCP saja: server, worker, tool, agent runtime, skrip operasi. Repo Dashboard dan llm-genai di luar cakupan. |
| Metode | Checklist TASK-25, pembacaan kode jalur sensitif, suite `tests/security/` dan test integrasi keamanan, `pip-audit`, `secret_scan.py` |

## Ringkasan

Tidak ada temuan **Critical**. Ada satu temuan **High** yang terbuka. Sifatnya operasional: ACL folder cookie browser belum dikunci di mesin produksi. Alatnya sudah ada dan tinggal dijalankan. Ada dua temuan **Medium** yang terbuka, keduanya sisa risiko yang dimitigasi lewat operasi. Tiga temuan Medium (F-02, F-03, dan F-08) sudah diperbaiki dalam review ini.

Acceptance criteria TASK-25:

1. **Tidak ada High/Critical terbuka: belum terpenuhi.** F-01 harus ditutup di mesin produksi.
2. **Prompt injection tidak menghasilkan aksi tulis di luar run atau pemanggilan URL internal: terpenuhi untuk model palsu.** Hasilnya 15/15 untuk strategist, 6/6 untuk researcher, dan 12/12 untuk tool tulis (`db_*` dan `tpl_render apply`) setelah F-08 diperbaiki. Uji dengan model sungguhan belum dijalankan.
3. **Secret dan cookie tidak muncul di log, DB, atau respons tool: terpenuhi untuk pola yang diuji.** Buktinya redaksi log, `secret_scan`, nama env untuk token di DB, dan pembatasan isi teks di log.

## Temuan terbuka

| ID | Tingkat | Temuan | Rekomendasi | Status |
|---|---|---|---|---|
| F-01 | High | `browser_profiles/` (berisi cookie login) mewarisi ACL induk. Di mesin dev, Authenticated Users dan BUILTIN\Users punya akses baca. | Jalankan `python scripts\lock_profiles.py --apply` sebagai user layanan di mesin produksi, lalu pastikan `lock_profiles.py` keluar 0 (langkah go-live 9). | Alat siap; belum diterapkan di produksi |
| F-02 | Medium | `data_export` terbuka untuk semua klien bertoolset `data`, padahal spesifikasi menyebut admin saja. | Putuskan: jadikan `admin_only`, atau perbarui spesifikasi dengan alasan bisnisnya. Mengubahnya bisa memutus klien yang sudah memakainya. | **Diperbaiki** (keputusan pemilik produk 2026-12-18): `data_export` kini `admin_only` (`test_data_export_is_admin_only`) |
| F-03 | Medium | Prompt `estimate`, `breakdown`, `tpl_generate`, dan `mission_plan` menyisipkan teks dari pengguna Dashboard (judul, deskripsi task, brief) dan ringkasan intel (`insight`, berasal dari data web dan sosmed) tanpa pembungkus `untrusted_content`. Keluarannya JSON terstruktur yang divalidasi skema, jadi dampaknya terbatas pada isi yang menyesatkan, bukan aksi di luar cakupan. | Bungkus variabel teks bebas dengan `untrusted_content` dan escape `<`. | **Diperbaiki**: `prompts.render` membungkus variabel yang terdaftar di `UNTRUSTED_VARS` (`tests/unit/test_prompt_untrusted.py`) |
| F-04 | Medium | Navigasi Chrome me-resolve DNS sendiri. SSRF guard mengecek alamat sebelum navigasi dan `final_url` sesudahnya, tetapi tidak bisa mengunci alamat yang dipakai Chrome (risiko DNS rebinding). | Jalankan worker di host atau jaringan yang tidak bisa menjangkau layanan internal, atau lewatkan Chrome melalui proxy penyaring (`proxy_url_env`). | Sisa risiko, mitigasi operasional |
| F-05 | Medium | Empat CVE `orjson` (PYSEC-2026-4403 s.d. 4406) belum punya versi perbaikan. | Pengecualian bertanggal di `security/audit-exceptions.json` (tinjau ulang paling lambat 2027-01-31). `orjson.loads` hanya menerima JSON dari Gateway, Dashboard, dan DB MCP. | Diterima sementara |
| F-06 | Low | Belum ada perintah untuk menghapus data satu orang atas permintaan. Prosedurnya masih manual lewat SQL. | Tambahkan perintah `manage.py` untuk menghapus berdasarkan handle atau URL; lihat kebijakan scraping §7. | **Diperbaiki**: `manage.py data-erase` (hitung dulu, hapus dengan `--yes`), `tests/integration/test_data_erasure.py` |
| F-07 | Low | Red-team baru memakai LLM palsu yang selalu menuruti payload. Belum ada data seberapa sering model sungguhan menurut. | Ulangi suite dengan model dari llm-genai setelah key Gateway valid. | Terbuka, tergantung llm-genai |
| F-08 | Medium | `db_create`/`db_update` untuk `watchlists` menerima `competitor_id` milik workspace lain, sehingga watchlist bisa menautkan kompetitor di luar cakupan. Ditemukan oleh red-team tool tulis. | Cek bahwa baris yang dirujuk ada di cakupan pemanggil. | **Diperbaiki**: `EntitySpec.references` + `write._check_references` menjawab `NOT_FOUND` (`test_watchlist_cannot_reference_other_workspace_competitor`, `test_prompt_injection_writes.py`) |
| F-09 | Low | `watchlists.schedule_id` bisa diisi ID jadwal mana saja. Tabel `mcp.schedules` tidak punya kolom workspace, dan saat ini tidak ada kode yang membaca kolom itu, jadi belum ada dampak. | Tambahkan cek referensi begitu jadwal diberi pemilik atau kolom ini mulai dipakai. | Terbuka, tanpa dampak saat ini |

## Diperbaiki dalam siklus review ini

| Area | Perbaikan | Bukti |
|---|---|---|
| SSRF | robots.txt diambil lewat klien dengan alamat terkunci; IPv4 desimal, heksa, dan oktal ditolak; redirect ikut dicek | `tests/security/test_ssrf.py` |
| Privasi LLM | Email disamarkan sebelum dikirim ke model | `tests/security/test_llm_privacy.py` |
| Privasi sosmed | `SOCIAL_PRIVACY_MODE=strict` menyamarkan handle penulis | `tests/security/test_social_privacy.py` |
| Rotasi key | Masa tumpang key lama yang bisa diatur, diakhiri oleh revoke | `tests/integration/test_key_rotation_overlap.py` |
| Prompt injection | Atribut `id` di pembungkus; posting sosmed di prompt sentimen dibungkus dan di-escape | `test_browser_extract.py`, `test_sentiment.py` |
| Scraping | `CRAWL_ALLOWED_HOURS` | `tests/integration/test_crawl_hours.py` |
| Log | Isi teks konten dipotong di debug, disembunyikan di level lain | `tests/unit/test_logging.py` |
| Folder cookie | Alat cek dan kunci ACL | `tests/unit/test_lock_profiles.py` |

## Status checklist TASK-25

| Bagian | Butir | Status |
|---|---|---|
| §1 Kredensial | Secret dari env, key klien HMAC + rotasi, token lewat nama env, rotasi webhook secret | Selesai |
| §1 Kredensial | ACL `browser_profiles/` | F-01 |
| §2 Akses | Grant DB di CI, rate limit, batas body dan jumlah item | Selesai |
| §2 Akses | ID lintas workspace dijawab `NOT_FOUND` | Selesai. Task, project, KB, intel, handle, job, dan report terbukti, termasuk antar-agent run (`test_ownership_not_found.py`). `kb_ingest` sumber report diganti dari `VALIDATION_ERROR` ke `NOT_FOUND`. |
| §2 Akses | Toolset admin hanya `is_admin` | Selesai: `db_sql_readonly`, `/admin/*`, dan `data_export` (F-02) |
| §3 Prompt injection | Pembungkus dan escape | Runtime agent, ekstraksi web, sintesis intel, sentimen, `estimate`, `breakdown`, `tpl_generate`, `mission_plan` |
| §3 Prompt injection | Tool tulis dibatasi ke cakupan run | Terbukti oleh red-team untuk `task_*`, `write_blocks`, `tpl_render apply`, dan `db_*` tulis (F-08 diperbaiki). `report_publish` belum ada sebagai tool. |
| §3 Prompt injection | Red-team 15 payload | Selesai dengan model palsu (F-07) |
| §4 Scraping | SSRF, robots, rate limit, jam crawl | Selesai (F-04 sisa risiko) |
| §4 Scraping | Dokumen kebijakan | Draf di `documentation/policy/scraping-privacy.md`, menunggu persetujuan |
| §5 Privasi | Retensi, mode privasi, email, log | Selesai |
| §6 Dependensi | `pip-audit`, versi Chrome | Selesai (F-05 pengecualian) |

## Yang tidak diperiksa

- Konfigurasi host produksi: firewall, akun layanan Windows, enkripsi disk, backup.
- Keamanan repo Dashboard dan llm-genai, termasuk cara keduanya menyimpan key MCP.
- Pengujian penetrasi aktif terhadap server yang berjalan.

## Tanda tangan reviewer

| Peran | Nama | Tanggal | Keputusan |
|---|---|---|---|
| Reviewer keamanan | | | |
| Pemilik sistem MCP | | | |
