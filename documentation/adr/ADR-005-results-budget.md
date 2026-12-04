# ADR-005 — Hasil terstruktur dan efisiensi token

**Status** · Tercatat dari implementasi

## Konteks

Dataset besar dan pengulangan panggilan menaikkan biaya konteks.

## Keputusan

Gunakan ringkasan, handle, paginasi, agregasi server, cache untuk operasi yang sesuai, dan budget LLM.

## Konsekuensi

Handle perlu ownership dan retensi. Output khusus kontrak mesin mengikuti skema yang disepakati.

[Dokumen terkait](../tasks/TASK-05-token-efficiency-layer.md)
