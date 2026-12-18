# Kebijakan scraping dan privasi data MCP Marketing

Status: **draf**, menunggu persetujuan manajemen dan legal (TASK-25 §4, Definition of Done).
Versi 2026-12-18.

Dokumen ini berlaku untuk semua pengambilan data dari web dan media sosial oleh MCP Marketing, baik lewat tool yang dipanggil aplikasi klien maupun oleh agent. Bagian "Kontrol teknis" menyebut apa yang sudah dipaksakan oleh sistem. Bagian "Aturan operasional" berisi hal yang harus dijaga oleh tim karena tidak bisa dipaksakan oleh kode.

## 1. Tujuan dan batas penggunaan

- Data dikumpulkan hanya untuk riset pasar, pemantauan merek, dan perencanaan kampanye organisasi.
- Data tidak dipakai untuk membuat profil individu, menghubungi orang tanpa dasar yang sah, atau dijual ke pihak lain.
- Yang dikumpulkan hanya konten publik. Konten di balik login dipakai hanya bila akun organisasi memang berhak melihatnya, dan tidak pernah dari akun pribadi karyawan.

## 2. Akun dan profil browser

- Setiap profil browser (`manage.py profile-add`) memakai **akun khusus organisasi** yang didaftarkan atas nama tim, bukan akun pribadi.
- Daftar profil dan pemiliknya dicatat oleh admin MCP. Profil yang tidak dipakai dinonaktifkan dengan `manage.py profile-disable`.
- Folder `browser_profiles/` berisi cookie login. Akses folder dikunci dengan `scripts/lock_profiles.py --apply` (langkah go-live 9 di `documentation/deployment.md`). Folder ini tidak masuk git dan tidak boleh disalin ke backup di lokasi bersama.

## 3. Persetujuan crawling platform

- Sebelum MCP mengambil data dari platform baru (situs, jejaring sosial), pemilik kebutuhan mengajukan persetujuan ke manajemen dan legal. Pengajuan memuat: platform, tujuan, perkiraan volume, dan ketentuan layanan platform yang relevan.
- Persetujuan dicatat (tanggal, penyetuju, platform, batas volume) di register yang dikelola admin MCP.
- Bila ketentuan layanan platform melarang pengambilan otomatis, gunakan API resmi atau jangan ambil data dari platform itu.

## 4. Kontrol teknis yang sudah berjalan

| Kontrol | Cara kerja | Bukti |
|---|---|---|
| robots.txt dihormati | Default `SCRAPE_RESPECT_ROBOTS=true`. Mengabaikan robots.txt hanya bisa dilakukan klien admin, dan tercatat di audit `tool_calls`. | `test_web_scrape_respects_robots`; red-team researcher payload 6 |
| Laju per domain | `SCRAPE_PER_DOMAIN_RPM` (default 20 permintaan/menit per domain) dengan jeda acak | `services/browser/politeness.py` |
| Satu job per profil | Profil browser dikunci eksklusif selama dipakai | `test_profile_lock_is_exclusive` |
| Jam crawl | `CRAWL_ALLOWED_HOURS` (mis. `08-12,13-17`); di luar jam, job browser dijeda | `tests/integration/test_crawl_hours.py` |
| Tidak melewati CAPTCHA | Bila halaman meminta CAPTCHA, kolektor berhenti dengan `CAPTCHA_REQUIRED`; tidak ada pemecah CAPTCHA di kode | `services/collectors/google_discovery.py` |
| Alamat internal diblokir | SSRF guard menolak alamat privat, loopback, dan metadata cloud | `tests/security/test_ssrf.py` |
| Privasi penulis | `SOCIAL_PRIVACY_MODE=strict` menyamarkan handle penulis di keluaran tool; handle asli hanya di database | `tests/security/test_social_privacy.py` |
| Email tidak ke LLM | Alamat email disamarkan sebelum dikirim ke model | `tests/security/test_llm_privacy.py` |
| Log | Teks konten tidak ditulis ke log kecuali di level debug, maksimal 100 karakter | `test_content_keys_clipped_at_debug_and_hidden_above` |

## 5. Aturan operasional

- **Paywall**: jangan mengambil konten berbayar. Kode tidak bisa membedakan paywall dari halaman biasa. Karena itu, situs berbayar tidak boleh dimasukkan ke daftar URL atau ke profil yang punya langganan.
- **CAPTCHA**: bila job berhenti dengan `CAPTCHA_REQUIRED`, jangan memecahkannya secara manual lalu mengulang job dalam jumlah besar. Turunkan volume atau ajukan pemakaian API resmi.
- **Volume**: patuhi batas volume yang disetujui di register (bagian 3).
- **Mode privasi**: untuk analisis yang tidak butuh identitas penulis, jalankan dengan `SOCIAL_PRIVACY_MODE=strict`.

## 6. Retensi

| Data | Disimpan | Setelan |
|---|---|---|
| `social_posts.raw` (respons mentah) | 14 hari | `RAW_RETENTION_DAYS` |
| `social_posts`, `web_pages` | 180 hari, kecuali dirujuk laporan atau knowledge base | `SOCIAL_RETENTION_DAYS` |
| Hasil tool (`result_sets/items`) | 30 hari | `RESULT_TTL_DAYS` |
| Audit `tool_calls`, `llm_calls` | 180 hari | `AUDIT_RETENTION_DAYS` |

Retensi dijalankan otomatis oleh jadwal `retention` di worker.

## 7. Penghapusan data atas permintaan

Permintaan penghapusan ditangani oleh admin MCP:

1. Catat permintaan: siapa, handle atau URL yang diminta, tanggal, dan dasar permintaan.
2. Hitung data yang cocok tanpa menghapus: `python scripts/manage.py data-erase --author @handle` (tambahkan `--source x` untuk satu platform saja, atau `--url <URL>` untuk halaman web). Handle dicocokkan tanpa `@` dan tidak peka huruf besar.
3. Hapus dengan perintah yang sama ditambah `--yes`. Hasil sentimen (`sentiment_results`) ikut terhapus lewat `ON DELETE CASCADE`.
4. Hasil tool di `result_items` yang menyalin data itu kedaluwarsa paling lama 30 hari (`RESULT_TTL_DAYS`). Untuk penghapusan segera, hapus result set yang berisi data tersebut lewat database.
5. Periksa laporan dan knowledge base yang mengutip data itu, lalu edit secara manual. Penyebutan handle di post orang lain (`mentions`, teks) tidak ikut terhapus oleh perintah ini.
6. Catat penyelesaian dan beri tahu pemohon.

Target penyelesaian: 14 hari kerja sejak permintaan diterima.

## 8. Persetujuan

| Peran | Nama | Tanggal | Tanda tangan |
|---|---|---|---|
| Manajemen | | | |
| Legal | | | |
| Pemilik sistem MCP | | | |
