"""Small shared helpers."""

import math
from typing import Sequence


def haversine_km(a: Sequence[float], b: Sequence[float]) -> float:
    """Great-circle distance between two (lat, lon) points."""
    lat1, lon1, lat2, lon2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 2 * 6371.0 * math.asin(math.sqrt(h))


def clock(minutes: float) -> str:
    """Minutes from midnight as HH:MM."""
    total = int(round(minutes))
    return f"{total // 60 % 24:02d}:{total % 60:02d}"


def duration(minutes: float) -> str:
    total = int(round(minutes))
    return f"{total // 60}h {total % 60}m"
