"""Road distances and travel times from OSRM, cached in SQLite."""

import json
import logging
import sqlite3
import urllib.request
from contextlib import closing
from typing import List, Sequence, Tuple

from ..utils import haversine_km

logger = logging.getLogger(__name__)

TRAFFIC = {"morning": 1.15, "afternoon": 1.0, "evening": 1.10}
FALLBACK_KMPH = 40.0
TABLE_BLOCK = 50  # public OSRM accepts up to 100 coordinates per table request

Point = Tuple[float, float]


def _key(point: Point) -> str:
    return f"{point[0]:.6f},{point[1]:.6f}"


class DistanceCacheService:
    def __init__(self, db_path: str, osrm_base_url: str):
        self.db_path = db_path
        self.osrm_base_url = osrm_base_url.rstrip("/")
        with closing(sqlite3.connect(db_path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS road_legs (origin TEXT, destination TEXT,"
                       " km REAL, minutes REAL, PRIMARY KEY (origin, destination))")

    def _fetch_table(self, sources: Sequence[Point], targets: Sequence[Point]):
        coords = ";".join(f"{lon},{lat}" for lat, lon in [*sources, *targets])
        first = len(sources)
        url = (f"{self.osrm_base_url}/table/v1/driving/{coords}?annotations=distance,duration"
               f"&sources={';'.join(map(str, range(first)))}"
               f"&destinations={';'.join(map(str, range(first, first + len(targets))))}")
        with urllib.request.urlopen(url, timeout=15) as response:
            data = json.load(response)
        if data.get("code") != "Ok":
            raise ValueError(f"OSRM answered {data.get('code')}")
        return data["distances"], data["durations"]

    def matrices(self, locations: List[Point]):
        """Return (km matrix, minutes per traffic period, source)."""
        keys = [_key(p) for p in locations]
        legs = {}
        with closing(sqlite3.connect(self.db_path)) as db:
            marks = ",".join("?" * len(set(keys)))
            for origin, destination, km, minutes in db.execute(
                    f"SELECT * FROM road_legs WHERE origin IN ({marks})", list(set(keys))):
                legs[origin, destination] = (km, minutes)

        missing = [(i, j) for i, a in enumerate(keys) for j, b in enumerate(keys)
                   if a != b and (a, b) not in legs]
        if missing:
            logger.info("Fetching %d road legs from OSRM", len(missing))
            fetched = self._fetch(locations, missing)
            with closing(sqlite3.connect(self.db_path)) as db, db:
                db.executemany("INSERT OR REPLACE INTO road_legs VALUES (?, ?, ?, ?)",
                               [(a, b, *leg) for (a, b), leg in fetched.items()])
            legs.update(fetched)

        estimated = 0
        size = len(locations)
        km = [[0.0] * size for _ in range(size)]
        minutes = [[0.0] * size for _ in range(size)]
        for i, a in enumerate(keys):
            for j, b in enumerate(keys):
                if a == b:
                    continue
                if (a, b) in legs:
                    km[i][j], minutes[i][j] = legs[a, b]
                else:  # never cached, so a later run can replace the estimate
                    estimated += 1
                    km[i][j] = haversine_km(locations[i], locations[j])
                    minutes[i][j] = km[i][j] / FALLBACK_KMPH * 60

        source = "osrm"
        if estimated:
            total = sum(a != b for a in keys for b in keys)
            source = "estimated" if estimated == total else "mixed"
            logger.warning("Using straight-line estimates for %d legs", estimated)
        times = {name: [[m * factor for m in row] for row in minutes]
                 for name, factor in TRAFFIC.items()}
        return km, times, source

    def _fetch(self, locations, missing):
        rows = sorted({i for i, _ in missing})
        cols = sorted({j for _, j in missing})
        fetched = {}
        for r in range(0, len(rows), TABLE_BLOCK):
            for c in range(0, len(cols), TABLE_BLOCK):
                src, dst = rows[r:r + TABLE_BLOCK], cols[c:c + TABLE_BLOCK]
                try:
                    distances, durations = self._fetch_table(
                        [locations[i] for i in src], [locations[j] for j in dst])
                except (OSError, ValueError, KeyError) as error:
                    logger.warning("OSRM unavailable: %s", error)
                    return fetched
                for x, i in enumerate(src):
                    for y, j in enumerate(dst):
                        meters, seconds = distances[x][y], durations[x][y]
                        if meters is not None and seconds is not None:
                            fetched[_key(locations[i]), _key(locations[j])] = (
                                meters / 1000, seconds / 60)
        return fetched
