# ADR-013 — Knowledge base dan aset pengetahuan

**Status** · Tercatat dari implementasi

## Konteks

Agent perlu retrieval terarah dan jejak sumber.

## Keputusan

Gunakan koleksi berscope, chunking, pencarian keyword atau vector, dan pgvector bila tersedia. Aset diregistrasi melalui tool kn_* yang tersedia.

## Konsekuensi

Mode cadangan vector cocok untuk koleksi kecil. Target knowledge engine v1 membutuhkan keputusan dan uji tambahan.

[Dokumen terkait](../tasks/TASK-19-vectordb-tools.md)
