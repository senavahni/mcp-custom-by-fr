# ADR-008 — Routing model dan kredensial Gateway

**Status** · Tercatat dari implementasi

## Konteks

MCP perlu model dan embedding dengan atribusi biaya.

## Keputusan

Pusatkan panggilan melalui klien Gateway dan route berdasarkan tujuan. Gunakan kredensial per agent bila dikonfigurasi.

## Konsekuensi

Fitur LLM bergantung pada Gateway. Lindungi kunci dan batasi operasi provisioning atau rotasi pada klien integrasi yang berwenang.

[Dokumen terkait](../llm-usage.md)
