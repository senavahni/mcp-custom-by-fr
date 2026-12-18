"""Jendela jam harian, mis. `CRAWL_ALLOWED_HOURS=08-12,13-17` (TASK-25 §4)."""

from __future__ import annotations

import re
from datetime import datetime

_WINDOW_RE = re.compile(r"^(\d{1,2})-(\d{1,2})$")
DAY_S = 24 * 3600

Windows = tuple[tuple[int, int], ...]


def parse_windows(spec: str) -> Windows:
    """`"08-17"` atau `"08-12,13-17"`: jam mulai inklusif, jam akhir eksklusif (0..24).

    String kosong berarti tanpa batas (tuple kosong).
    """
    windows = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        match = _WINDOW_RE.match(part)
        if match is None:
            raise ValueError(f"jendela jam tidak valid: {part!r} (format HH-HH, mis. 08-17)")
        start, end = int(match[1]), int(match[2])
        if not 0 <= start < end <= 24:
            raise ValueError(f"jendela jam tidak valid: {part!r} (0 <= mulai < akhir <= 24)")
        windows.append((start, end))
    return tuple(sorted(windows))


def seconds_until_allowed(windows: Windows, at: datetime) -> int:
    """0 bila `at` (waktu lokal) di dalam jendela; selain itu detik sampai jendela berikutnya."""
    if not windows:
        return 0
    second = at.hour * 3600 + at.minute * 60 + at.second
    if any(start * 3600 <= second < end * 3600 for start, end in windows):
        return 0
    later = [start * 3600 - second for start, _ in windows if start * 3600 > second]
    if later:
        return min(later)
    return windows[0][0] * 3600 + DAY_S - second
