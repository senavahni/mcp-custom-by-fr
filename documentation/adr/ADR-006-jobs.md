# ADR-006 — Antrean job dan worker PostgreSQL

**Status** · Tercatat dari implementasi

## Konteks

Collector dan analisis dapat melampaui durasi panggilan MCP.

## Keputusan

Pisahkan worker dengan antrean PostgreSQL, pengambilan job berbasis SKIP LOCKED, heartbeat, checkpoint, dan pembatalan.

## Konsekuensi

Worker bisa diskalakan melalui beberapa proses. Handler perlu mempertimbangkan retry dan efek samping.

[Dokumen terkait](../tasks/TASK-07-job-queue-worker.md)
