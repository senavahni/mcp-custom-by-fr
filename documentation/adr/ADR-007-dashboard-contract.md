# ADR-007 — Kontrak Dashboard dan webhook

**Status** · Tercatat dari implementasi

## Konteks

Dashboard memerlukan progres run dan perubahan data yang melewati aturan domainnya.

## Keputusan

Pertahankan tool pm_* dan outbox webhook bertanda tangan. Gunakan Service API untuk operasi tulis yang relevan di luar run.

## Konsekuensi

Urutan dan idempotensi event menjadi bagian dari kontrak. Migrasi harus menjaga kontrak yang dipakai Dashboard saat ini.

[Dokumen terkait](../contract-report.md)
