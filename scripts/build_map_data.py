from __future__ import annotations

import json
import math
from pathlib import Path
from urllib.request import Request, urlopen

SOURCE_URL = "https://dapodikjatim.online/gis/data/pendidikan_PT.geojson"
OUTPUT_PATH = Path(__file__).resolve().parents[1] / "data" / "sekolah_jatim.geojson"


def build_feature_collection() -> dict[str, object]:
    request = Request(
        SOURCE_URL,
        headers={
            "User-Agent": "EduGraphJatim/1.0 (public education map data refresh)",
            "Accept": "application/geo+json, application/json",
        },
    )
    with urlopen(request, timeout=45) as response:
        source = json.load(response)

    features = []
    for feature in source.get("features", []):
        properties = feature.get("properties") or {}
        geometry = feature.get("geometry") or {}
        coordinates = geometry.get("coordinates") or []
        if (
            geometry.get("type") != "Point"
            or len(coordinates) < 2
            or properties.get("PROVNS") != "JAWA TIMUR"
            or properties.get("KODEBP_LBL") not in {"SMA", "SMK"}
            or not properties.get("NAMOBJ")
            or not properties.get("REMARK")
            or properties.get("STSPND") not in {"Negeri", "Swasta"}
        ):
            continue

        longitude, latitude = map(float, coordinates[:2])
        if (
            not math.isfinite(longitude)
            or not math.isfinite(latitude)
            or not 110 <= longitude <= 116
            or not -9 <= latitude <= -5
        ):
            continue

        pupil_count = properties.get("MURID")
        pupil_count = int(pupil_count) if isinstance(pupil_count, (int, float)) else None
        source_fields = {
            str(key).casefold(): value
            for key, value in properties.items()
            if value is not None and str(value).strip()
        }
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [longitude, latitude]},
            "properties": {
                "object_id": properties.get("OBJECTID"),
                "feature_code": properties.get("FCODE"),
                "npsn": str(properties["REMARK"]),
                "name": str(properties["NAMOBJ"]),
                "jenjang": str(properties["KODEBP_LBL"]),
                "status": str(properties["STSPND"]),
                "alamat": str(properties.get("ALAMAT") or ""),
                "kelurahan": str(properties.get("DESKEL") or ""),
                "kabupaten": str(properties.get("KABKOT") or ""),
                "kecamatan": str(properties.get("KECAMA") or ""),
                "provinsi": str(properties.get("PROVNS") or ""),
                "kode_pos": str(properties.get("KODPOS") or ""),
                "akreditasi": str(properties.get("AKREDI") or ""),
                "mutu": str(properties.get("MUTU") or ""),
                "murid": pupil_count,
                "sinkron_terakhir": str(properties.get("SINKRON") or ""),
                "telepon": str(properties.get("TELEPO") or ""),
                "email": str(properties.get("EMAIL") or ""),
                "situs": str(properties.get("SITUS") or ""),
                "sistem_koordinat": str(properties.get("SRS_ID") or ""),
                "metadata_sumber": str(properties.get("METADATA") or ""),
                "atribut_sumber": source_fields,
            },
        })

    if not features:
        raise ValueError("Tidak ada titik SMA/SMK Jawa Timur yang lolos validasi.")
    return {"type": "FeatureCollection", "features": features}


def main() -> None:
    collection = build_feature_collection()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8", newline="") as output_file:
        json.dump(collection, output_file, ensure_ascii=False, separators=(",", ":"))
    print(f"Tersimpan {len(collection['features'])} titik sekolah ke {OUTPUT_PATH}")


if __name__ == "__main__":
    main()