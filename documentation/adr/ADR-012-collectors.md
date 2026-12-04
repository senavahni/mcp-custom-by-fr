# ADR-012 — Adapter web, browser, dan sumber sosial

**Status** · Tercatat dari implementasi

## Konteks

Website, X, Threads, dan Trends punya akses serta limit berbeda.

## Keputusan

Gunakan adapter per sumber, worker browser dan profil bila dibutuhkan, validasi URL, serta kebijakan crawl. Pertahankan parser terpisah dari kontrak tool.

## Konsekuensi

Jalur fallback dan login perlu uji live. Profil browser harus diperlakukan sebagai data sensitif.

[Dokumen terkait](../tasks/TASK-14-browser-profile-selenium-scraping.md)
