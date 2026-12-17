"""Penyamaran data pribadi sebelum teks dikirim ke LLM (TASK-25).

Alamat email diganti `[email]@<domain>`: bagian lokal (nama orang) disembunyikan, domain tetap ada
karena berguna untuk analisis perusahaan. Berlaku untuk isi pesan dan argumen tool call.
"""

from __future__ import annotations

import re
from typing import Any

EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]+@((?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,})(?![\w-])")
MASK = r"[email]@\1"


def mask_text(text: str) -> str:
    return EMAIL.sub(MASK, text)


def _mask_content(content: Any) -> Any:
    if isinstance(content, str):
        return mask_text(content)
    if isinstance(content, list):
        return [
            {**part, "text": mask_text(part["text"])}
            if isinstance(part, dict) and isinstance(part.get("text"), str)
            else part
            for part in content
        ]
    return content


def _mask_tool_call(call: dict[str, Any]) -> dict[str, Any]:
    fn = call.get("function")
    if not isinstance(fn, dict) or not isinstance(fn.get("arguments"), str):
        return call
    return {**call, "function": {**fn, "arguments": mask_text(fn["arguments"])}}


def mask_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Salinan `messages` dengan email disamarkan; pesan asli tidak diubah."""
    masked = []
    for msg in messages:
        out = {**msg, "content": _mask_content(msg.get("content"))} if "content" in msg else msg
        calls = msg.get("tool_calls")
        if isinstance(calls, list):
            out = {**out, "tool_calls": [_mask_tool_call(c) for c in calls]}
        masked.append(out)
    return masked
