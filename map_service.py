from __future__ import annotations

import json
import re
import unicodedata
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
MAP_DATA_PATH = BASE_DIR / "data" / "sekolah_jatim.geojson"
MAP_SOURCE_NAME = "GeoPortal Pendidikan Jawa Timur (Dapodik)"
MAP_SOURCE_URL = "https://dapodikjatim.online/gis/data/pendidikan_PT.geojson"
MAP_ACCESSED_ON = "6 Desember 2026"


@lru_cache(maxsize=1)
def load_school_features() -> tuple[dict[str, Any], ...]:
    if not MAP_DATA_PATH.is_file():
        return ()

    with MAP_DATA_PATH.open(encoding="utf-8") as source_file:
        collection = json.load(source_file)

    if collection.get("type") != "FeatureCollection":
        return ()

    features = []
    for feature in collection.get("features", []):
        geometry = feature.get("geometry") or {}
        properties = feature.get("properties") or {}
        coordinates = geometry.get("coordinates") or []
        if (
            geometry.get("type") != "Point"
            or len(coordinates) < 2
            or properties.get("jenjang") not in {"SMA", "SMK"}
            or not properties.get("npsn")
            or not properties.get("name")
        ):
            continue

        longitude, latitude = coordinates[:2]
        if not (110 <= longitude <= 116 and -9 <= latitude <= -5):
            continue
        features.append(feature)

    return tuple(features)


def map_regions() -> list[str]:
    return sorted({feature["properties"].get("kabupaten", "") for feature in load_school_features()} - {""})


def map_count(level: str) -> int:
    return sum(feature["properties"]["jenjang"] == level for feature in load_school_features())


def normalize_search_text(value: Any) -> str:
    normalized = unicodedata.normalize("NFKD", str(value)).casefold()
    unaccented = "".join(character for character in normalized if not unicodedata.combining(character))
    return re.sub(r"[^a-z0-9]+", " ", unaccented).strip()


def matches_school_search(properties: dict[str, Any], search: str, allow_fuzzy: bool = True) -> bool:
    query_tokens = normalize_search_text(search).split()
    if not query_tokens:
        return True

    query_text = " ".join(query_tokens)
    name_text = normalize_search_text(properties.get("name", ""))
    if query_text in name_text or all(token in name_text for token in query_tokens):
        return True

    location_keys = ("alamat", "kelurahan", "kecamatan", "kabupaten", "provinsi", "kode_pos")
    location_text = normalize_search_text(" ".join(str(properties.get(key, "")) for key in location_keys))
    if all(token in location_text for token in query_tokens):
        return True

    identity_text = normalize_search_text(str(properties.get("npsn", "")))
    if len(query_tokens) == 1 and query_tokens[0] in identity_text:
        return True
    if not allow_fuzzy:
        return False

    name_words = normalize_search_text(properties.get("name", "")).split()
    unmatched_tokens = [
        token for token in query_tokens
        if not any(token in word for word in name_words)
    ]
    if len(unmatched_tokens) != 1 or len(unmatched_tokens[0]) < 3:
        return False
    return any(SequenceMatcher(None, unmatched_tokens[0], word).ratio() >= 0.72 for word in name_words)


def filter_map_features(
    level: str,
    status: str = "Semua",
    region: str = "",
    search: str = "",
) -> dict[str, Any]:
    if level not in {"SMA", "SMK"}:
        raise ValueError("Jenjang peta hanya menerima SMA atau SMK.")
    if status not in {"Semua", "Negeri", "Swasta"}:
        raise ValueError("Status peta tidak valid.")

    query = search.strip()[:100]
    candidates = []
    for feature in load_school_features():
        properties = feature["properties"]
        if properties["jenjang"] != level:
            continue
        if status != "Semua" and properties.get("status") != status:
            continue
        if region and properties.get("kabupaten") != region:
            continue
        candidates.append(feature)

    if not query:
        matches = candidates
    else:
        exact_matches = [
            feature for feature in candidates
            if matches_school_search(feature["properties"], query, allow_fuzzy=False)
        ]
        matches = exact_matches or [
            feature for feature in candidates
            if matches_school_search(feature["properties"], query)
        ]

    return {"type": "FeatureCollection", "features": matches}


def subdistrict_access_gaps(level: str) -> dict[str, Any]:
    """Identify subdistricts (kecamatan) with private schools but zero public schools."""
    if level not in {"SMA", "SMK"}:
        raise ValueError("Jenjang peta hanya menerima SMA atau SMK.")

    groups: dict[tuple[str, str], dict[str, int]] = {}
    for feature in load_school_features():
        properties = feature["properties"]
        if properties.get("jenjang") != level:
            continue
        kabupaten = str(properties.get("kabupaten") or "").strip()
        kecamatan = str(properties.get("kecamatan") or "").strip()
        if not kabupaten or not kecamatan:
            continue
        bucket = groups.setdefault(
            (kabupaten, kecamatan),
            {"public_schools": 0, "private_schools": 0, "total_pupils": 0},
        )
        if properties.get("status") == "Negeri":
            bucket["public_schools"] += 1
        else:
            bucket["private_schools"] += 1
        bucket["total_pupils"] += int(properties.get("murid") or 0)

    gaps = [
        {
            "kabupaten": kabupaten,
            "kecamatan": kecamatan,
            "private_schools": stats["private_schools"],
            "total_pupils": stats["total_pupils"],
        }
        for (kabupaten, kecamatan), stats in groups.items()
        if stats["public_schools"] == 0 and stats["private_schools"] > 0
    ]
    gaps.sort(
        key=lambda item: (
            -item["total_pupils"],
            -item["private_schools"],
            item["kabupaten"],
            item["kecamatan"],
        )
    )

    total_subdistricts = len(groups)
    no_public_count = len(gaps)
    return {
        "level": level,
        "total_subdistricts": total_subdistricts,
        "no_public_count": no_public_count,
        "no_public_pct": (100.0 * no_public_count / total_subdistricts) if total_subdistricts else 0.0,
        "gaps": gaps,
    }