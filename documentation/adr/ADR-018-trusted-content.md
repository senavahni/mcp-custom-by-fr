# ADR-018 — Konten eksternal dan operasi tulis

**Status** · Tercatat dari implementasi

## Konteks

Kolektor dan dokumen dapat membawa teks yang mencoba mengarahkan agent.

## Keputusan

Perlakukan konten eksternal sebagai data dan bungkus pada alur yang sudah mendukung penandaan. Terapkan otorisasi operasi dan scope secara independen di server.

## Konsekuensi

Penandaan membantu agent mengenali data. Audit permukaan lain dan uji skenario injeksi yang dicatat di TASK-25.

[Dokumen terkait](../tasks/TASK-25-security-hardening.md)
