# ADR-016 — Observability, QA, dan deployment

**Status** · Baseline dan target

## Konteks

Server, worker, dan integrasi harus dapat diuji serta dirilis secara mandiri.

## Keputusan

Pertahankan health, metrics, log, dan skrip operasi. Tambahkan smoke standalone, contract test per integrasi, dan verifikasi staging sebelum cutover.

## Konsekuensi

Pengujian terpisah memudahkan diagnosis. Bukti UAT dan go-live tetap diperlukan untuk alur gabungan.

[Dokumen terkait](../operations.md)
