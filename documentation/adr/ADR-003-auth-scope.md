# ADR-003 — Autentikasi dan scope resource

**Status** · Tercatat dari implementasi

## Konteks

Klien, agent, dan admin memerlukan hak akses berbeda.

## Keputusan

Gunakan API key per klien, hash HMAC dengan pepper, rate limit, pemeriksaan toolset, serta scope workspace atau ownership sesuai resource.

## Konsekuensi

Filter discovery saja tidak cukup untuk otorisasi resource. Audit cakupan melalui TASK-25.

[Dokumen terkait](../tasks/TASK-25-security-hardening.md)
