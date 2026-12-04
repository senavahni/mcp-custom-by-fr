# ADR-014 — Sentimen dan pipeline riset Intel

**Status** · Tercatat dari implementasi

## Konteks

Riset perlu progres per tahap dan biaya model yang terukur.

## Keputusan

Gabungkan collector, statistik, sentimen lokal atau LLM sesuai konfigurasi, dan sintesis dalam job bertahap. Gunakan event Intel untuk progres.

## Konsekuensi

Keberhasilan job tergantung sumber dan model. Skema kontrak dan dukungan runtime tiap jenis job harus diverifikasi saat rilis.

[Dokumen terkait](../MCP_SPEC.md)
