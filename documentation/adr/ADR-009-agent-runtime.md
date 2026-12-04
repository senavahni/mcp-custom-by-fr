# ADR-009 — Runtime dan profil agent

**Status** · Tercatat dari implementasi

## Konteks

Agent membutuhkan instruksi, tool, dan batas eksekusi yang berbeda.

## Keputusan

Jalankan loop tool-calling menggunakan profil berversi atau tersimpan, toolset, route, budget, dan batas langkah.

## Konsekuensi

Perubahan profil memengaruhi run berikutnya. Tool yang mengubah data tetap memerlukan otorisasi server.

[Dokumen terkait](../agents.md)
