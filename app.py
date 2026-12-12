from __future__ import annotations

import csv
import io
import os
import re
from datetime import date
from functools import lru_cache
from pathlib import Path

import pandas as pd
import requests
from flask import Flask, Response, abort, jsonify, render_template, request

from data_service import (
    PTK_SOURCE_URL,
    classify_profiles,
    compare_region_profiles,
    dashboard_analysis,
    equity_statistics,
    filter_profiles_by_status,
    load_profiles,
    query_results,
    region_capacity_needs,
)
from graph_service import GraphService
from map_service import (
    MAP_ACCESSED_ON,
    MAP_SOURCE_NAME,
    MAP_SOURCE_URL,
    filter_map_features,
    load_school_features,
    subdistrict_access_gaps,
)
from ai_assistant import AIAssistant

def _load_dotenv(env_path: Path | None = None) -> None:
    """Load key=value pairs from local .env into os.environ without overwriting existing vars."""
    path = env_path or (Path(__file__).resolve().parent / ".env")
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        os.environ.setdefault(key, value)


_load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "local-only-change-before-deploy")

graph = GraphService()
ai_assistant = AIAssistant()


@app.context_processor
def inject_map_source():
    return {"map_source_url": MAP_SOURCE_URL}

QUERY_SPECS = [
    (1, "A", "Murid per sekolah SMA", "Kabupaten/kota mana yang memiliki murid rata-rata per sekolah SMA tertinggi?", "jumlah murid SMA total / jumlah sekolah SMA total", "Urutkan rasio menurun; SMA saja."),
    (2, "A", "Murid per sekolah SMK", "Kabupaten/kota mana yang memiliki murid rata-rata per sekolah SMK tertinggi?", "jumlah murid SMK total / jumlah sekolah SMK total", "Urutkan rasio menurun; SMK saja."),
    (3, "B", "Murid per guru SMA", "Wilayah mana yang memiliki rasio murid per guru SMA tertinggi?", "jumlah murid SMA total / jumlah guru SMA total", "Urutkan rasio menurun; SMA saja."),
    (4, "B", "Murid per guru SMK", "Wilayah mana yang memiliki rasio murid per guru SMK tertinggi?", "jumlah murid SMK total / jumlah guru SMK total", "Urutkan rasio menurun; SMK saja."),
    (5, "C", "Penalaran kapasitas SMA", "Wilayah mana yang melampaui pembanding provinsi untuk kedua rasio SMA?", "murid/sekolah > acuan dan murid/guru > acuan", "Aturan: dua indikator di atas rerata tertimbang provinsi menjadi Prioritas tinjauan; satu indikator menjadi Perlu ditinjau."),
    (6, "C", "Penalaran kapasitas SMK", "Wilayah mana yang melampaui pembanding provinsi untuk kedua rasio SMK?", "murid/sekolah > acuan dan murid/guru > acuan", "Aturan: dua indikator di atas rerata tertimbang provinsi menjadi Prioritas tinjauan; satu indikator menjadi Perlu ditinjau."),
    (7, "D", "Komposisi negeri-swasta SMA", "Bagaimana komposisi sekolah dan murid negeri-swasta pada tiap wilayah SMA?", "jumlah sekolah/murid negeri atau swasta / total SMA", "Bandingkan porsi penyedia layanan dan murid, dengan sumber per profil."),
    (8, "D", "Komposisi negeri-swasta SMK", "Bagaimana komposisi sekolah dan murid negeri-swasta pada tiap wilayah SMK?", "jumlah sekolah/murid negeri atau swasta / total SMK", "Bandingkan porsi penyedia layanan dan murid, dengan sumber per profil."),
]


def active_data():
    return load_profiles()


def format_rows(records):
    formatted = []
    for record in records:
        item = {}
        for key, value in record.items():
            if isinstance(value, float):
                item[key] = round(value, 2)
            else:
                item[key] = value
        formatted.append(item)
    return formatted


def geoportal_region_name(region: str) -> str:
    if region.startswith("Kabupaten "):
        return "Kab. " + region[len("Kabupaten "):]
    return region


@app.route("/")
def index():
    """Landing page with platform profile, live overview, and action pillars"""
    profiles, dataset_mode = active_data()
    sma_summary = dashboard_analysis(profiles, "SMA")["summary"]
    smk_summary = dashboard_analysis(profiles, "SMK")["summary"]
    region_options = sorted(profiles["nama_wilayah"].astype(str).unique().tolist())
    graph_counts = graph.counts()
    return render_template(
        "index.html",
        page="home",
        graph=graph,
        graph_counts=graph_counts,
        dataset_mode=dataset_mode,
        sma_summary=sma_summary,
        smk_summary=smk_summary,
        region_options=region_options,
        school_map_points=len(load_school_features()),
        map_accessed_on=MAP_ACCESSED_ON,
        map_source_name=MAP_SOURCE_NAME,
        teacher_source_url=PTK_SOURCE_URL,
    )


@app.route("/dashboard")
def dashboard():
    profiles, dataset_mode = active_data()
    level = request.args.get("jenjang", "SMA").upper()
    if level not in ("SMA", "SMK"):
        level = "SMA"
    status = request.args.get("status", "Semua")
    region = request.args.get("wilayah", "").strip()
    try:
        analysis = dashboard_analysis(profiles, level, status, region)
    except ValueError:
        abort(400)
    summary_data = analysis["summary"]
    metric = request.args.get("metrik", "murid_per_sekolah")
    if metric not in ("murid_per_sekolah", "murid_per_guru"):
        metric = "murid_per_sekolah"
    if metric == "murid_per_guru" and not summary_data["teacher_data_available"]:
        metric = "murid_per_sekolah"

    filtered_profiles = filter_profiles_by_status(profiles, status)
    all_analyzed, benchmarks = classify_profiles(filtered_profiles, level)
    analyzed = all_analyzed if not region else all_analyzed[all_analyzed["nama_wilayah"] == region]
    metric_label = "Murid / sekolah" if metric == "murid_per_sekolah" else "Murid / guru"
    chart_rows = sorted(
        analysis["rows"],
        key=lambda item: item.get(metric) if item.get(metric) is not None else -1,
        reverse=True,
    )[:8]
    chart_data = {
        "labels": [item["nama_wilayah"] for item in chart_rows],
        "values": [round(float(item[metric]), 2) if item.get(metric) is not None else 0 for item in chart_rows],
        "benchmark": round(benchmarks[metric], 2),
        "unit": "murid/sekolah" if metric == "murid_per_sekolah" else "murid/guru",
    }

    level_comparison = []
    for comparison_level in ("SMA", "SMK"):
        comparison_analysis = dashboard_analysis(profiles, comparison_level, status, region)
        level_comparison.append(comparison_analysis["summary"] | {"level": comparison_level})
    maximum_ratio = max((item["pupils_per_school"] for item in level_comparison), default=0.0)
    for item in level_comparison:
        item["ratio_scale_pct"] = (
            100 * item["pupils_per_school"] / maximum_ratio if maximum_ratio else 0.0
        )

    comparison_analysis = dashboard_analysis(profiles, level, "Semua")
    comparison_options = [
        row["nama_wilayah"] for row in comparison_analysis["comparison_rows"]
    ]
    suggested_pair = analysis["suggested_pair"]
    compare_a = request.args.get("banding_a", suggested_pair[0] if suggested_pair else "")
    compare_b = request.args.get("banding_b", suggested_pair[1] if len(suggested_pair) > 1 else "")
    if compare_a not in comparison_options:
        compare_a = next((name for name in suggested_pair if name in comparison_options), "")
    if compare_b not in comparison_options or compare_b == compare_a:
        compare_b = next((name for name in comparison_options if name != compare_a), "")
    comparison = compare_region_profiles(comparison_analysis, compare_a, compare_b)
    composition_summary = dashboard_analysis(profiles, level, "Semua", region)["summary"]
    profile_all_status = composition_summary if region else None

    profile_schools = []
    profile_school_total_count = 0
    if region and load_school_features():
        profile_features = filter_map_features(level, status, geoportal_region_name(region))
        profile_school_total_count = len(profile_features["features"])
        profile_schools = [
            {
                "name": feature["properties"].get("name", "Sekolah"),
                "status": feature["properties"].get("status", "-"),
                "kecamatan": feature["properties"].get("kecamatan", "-"),
                "murid": feature["properties"].get("murid"),
                "akreditasi": feature["properties"].get("akreditasi", "-"),
            }
            for feature in sorted(
                profile_features["features"],
                key=lambda feature: str(feature["properties"].get("name", "")).casefold(),
            )[:8]
        ]
    # CSV stats per region for profile panel
    region_csv_stats = None
    if region and dataset_mode == "csv":
        _filtered = profiles[(profiles["nama_wilayah"] == region) & (profiles["jenjang"] == level)]
        if not _filtered.empty:
            _row = _filtered.iloc[0]
            _guru_total = int(_row["jumlah_guru_negeri"]) + int(_row["jumlah_guru_swasta"])
            _murid_total = int(_row["jumlah_murid_negeri"]) + int(_row["jumlah_murid_swasta"])
            _sekolah_total = int(_row["jumlah_sekolah_negeri"]) + int(_row["jumlah_sekolah_swasta"])
            region_csv_stats = {
                "jumlah_guru_negeri": int(_row["jumlah_guru_negeri"]),
                "jumlah_guru_swasta": int(_row["jumlah_guru_swasta"]),
                "jumlah_guru_total": _guru_total,
                "jumlah_murid_negeri": int(_row["jumlah_murid_negeri"]),
                "jumlah_murid_swasta": int(_row["jumlah_murid_swasta"]),
                "jumlah_murid_total": _murid_total,
                "jumlah_sekolah_negeri": int(_row["jumlah_sekolah_negeri"]),
                "jumlah_sekolah_swasta": int(_row["jumlah_sekolah_swasta"]),
                "jumlah_sekolah_total": _sekolah_total,
                "murid_per_guru": round(_murid_total / _guru_total, 1) if _guru_total else None,
                "periode_data": str(_row["periode_data"]),
                "sumber": str(_row["sumber"]),
            }
    # Choropleth data for map (rasio per kabupaten)
    import math as _math
    from data_service import enrich_profiles as _enrich_profiles
    choropleth_rows = []
    _all_level = _enrich_profiles(profiles[profiles["jenjang"] == level].copy())
    for _, _r in _all_level.iterrows():
        _ratio = _r.get("murid_per_sekolah")
        try:
            _ratio_f = float(_ratio) if _ratio is not None else None
        except (TypeError, ValueError):
            _ratio_f = None
        if _ratio_f is not None and not _math.isnan(_ratio_f):
            _geo_name = geoportal_region_name(str(_r["nama_wilayah"]))
            choropleth_rows.append({"kabupaten": _geo_name, "ratio": round(_ratio_f, 1), "region": str(_r["nama_wilayah"])})
    choropleth_data = choropleth_rows
    map_features = filter_map_features(level, status, geoportal_region_name(region))
    graph_counts = graph.counts()
    return render_template(
        "dashboard.html", page="dashboard", level=level, metric=metric,
        metric_label=metric_label, summary=summary_data, analyzed=analyzed,
        chart_data=chart_data, dataset_mode=dataset_mode, graph=graph,
        graph_counts=graph_counts, level_comparison=level_comparison,
        insights=analysis["insights"], analysis=analysis,
        status=status, region=region, region_options=analysis["regions"],
        comparison_options=comparison_options,
        compare_a=compare_a, compare_b=compare_b, comparison=comparison,
        profile_schools=profile_schools, profile_school_total_count=profile_school_total_count,
        profile_all_status=profile_all_status, composition_summary=composition_summary,
        map_available=bool(load_school_features()),
        map_point_count=len(map_features["features"]), map_source_name=MAP_SOURCE_NAME,
        map_source_url=MAP_SOURCE_URL, map_accessed_on=MAP_ACCESSED_ON,
        region_csv_stats=region_csv_stats, choropleth_data=choropleth_data,
    )


@app.route("/unduh/ringkasan.csv")
def download_dashboard_csv():
    profiles, _ = active_data()
    level = request.args.get("jenjang", "SMA").upper()
    status = request.args.get("status", "Semua")
    region = request.args.get("wilayah", "").strip()
    try:
        analysis = dashboard_analysis(profiles, level, status, region)
    except ValueError:
        abort(400)

    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow([
        "Wilayah", "Jenjang", "Status filter", "Jumlah murid", "Jumlah sekolah",
        "Sekolah negeri", "Sekolah swasta", "Murid per sekolah",
        "Selisih murid per sekolah dari rerata tertimbang (%)", "Murid per guru",
        "Selisih murid per guru dari rerata tertimbang (%)", "Porsi sekolah swasta (%)",
        "Porsi murid swasta (%)", "Kesenjangan konsentrasi (poin persentase)",
    ])
    for item in analysis["rows"]:
        writer.writerow([
            item["nama_wilayah"], level, status, item["jumlah_murid_total"],
            item["jumlah_sekolah_total"], item["jumlah_sekolah_negeri"],
            item["jumlah_sekolah_swasta"], item["murid_per_sekolah"],
            item["selisih_persen"], item["murid_per_guru"],
            item["selisih_murid_per_guru_persen"], item["porsi_sekolah_swasta_pct"],
            item["porsi_murid_swasta_pct"], item["kesenjangan_konsentrasi_pp"],
        ])
    filename = f"ringkasan_{level.lower()}_{status.lower()}.csv"
    return Response(
        "\ufeff" + output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.route("/kueri")
def queries():
    profiles, dataset_mode = active_data()
    query_id = request.args.get("id", default=1, type=int)
    if query_id not in range(1, 9):
        query_id = 1
    spec = QUERY_SPECS[query_id - 1]
    level = "SMA" if query_id in (1, 3, 5, 7) else "SMK"
    result_frame, detail = query_results(profiles, level, query_id)
    period = str(profiles["periode_data"].iloc[0]) if not profiles.empty else ""
    graph_rows = graph.run_vital_query(query_id, level, period) if dataset_mode == "csv" else None
    execution_source = "Neo4j · Cypher" if graph_rows else (
        "GeoPortal · agregasi lokal" if dataset_mode == "geoportal" else "Pandas · mode lokal"
    )
    rows = format_rows(graph_rows if graph_rows else result_frame.to_dict(orient="records"))
    return render_template(
        "queries.html", page="queries", specs=QUERY_SPECS, selected=spec,
        rows=rows, detail=detail, execution_source=execution_source,
        dataset_mode=dataset_mode, graph=graph,
        teacher_source_url=PTK_SOURCE_URL,
    )


@app.route("/skema")
def schema():
    profiles, dataset_mode = active_data()
    graph_counts = graph.counts()
    labels = [
        ("WilayahAdministratif", "Wilayah > Provinsi > Kabupaten/Kota", "kode, nama, jenis"),
        ("SatuanPendidikan", "PendidikanMenengah > SMA / SMK", "kode, nama"),
        ("ProfilLayanan", "ProfilLayananSMA / ProfilLayananSMK", "12 atribut kapasitas dan identitas"),
        ("PeriodePendidikan", "PeriodeData", "periode"),
        ("SumberData", "SumberGeoPortal / SumberDataIndukPTK", "nama, URL, tanggalAkses, statusVerifikasi"),
        ("Indikator", "RasioMuridPerSekolah / RasioMuridPerGuru", "nilai, rumus, satuan"),
        ("HasilAnalisis", "PrioritasTinjauan / PerluDitinjau / Pemantauan", "kategori, indikatorPemicu, nilaiAcuan, waktuAnalisis"),
        ("Sekolah", "SekolahSMA / SekolahSMK", "NPSN, nama, status"),
        ("Koordinat", "KoordinatTerverifikasi", "latitude, longitude, tanggalPembaruan"),
    ]
    relations = ["BAGIAN_DARI", "MEMILIKI_PROFIL", "UNTUK_JENJANG", "UNTUK_PERIODE", "SUMBER_DARI", "MEMILIKI_INDIKATOR", "DIKLASIFIKASIKAN_SEBAGAI", "MELIPUTI_WILAYAH", "MEREPRESENTASIKAN_PERIODE"]
    return render_template("schema.html", page="schema", labels=labels, relations=relations, dataset_mode=dataset_mode, graph=graph, graph_counts=graph_counts, profiles=len(profiles))


@app.route("/studio")
def studio():
    """Policy What-If Simulator, Subdistrict Access Gap Detector, and Research Citations"""
    profiles, dataset_mode = active_data()
    level = request.args.get("jenjang", "SMA").upper()
    if level not in ("SMA", "SMK"):
        level = "SMA"

    simulator_payload = {}
    for lv in ("SMA", "SMK"):
        classified, benchmarks = classify_profiles(profiles, lv)
        rows = []
        for _, row in classified.sort_values("nama_wilayah").iterrows():
            needs = region_capacity_needs(row, benchmarks)
            rows.append({
                "nama_wilayah": str(row["nama_wilayah"]),
                "jumlah_sekolah_total": int(row["jumlah_sekolah_total"]),
                "jumlah_sekolah_negeri": int(row["jumlah_sekolah_negeri"]),
                "jumlah_sekolah_swasta": int(row["jumlah_sekolah_swasta"]),
                "jumlah_murid_total": int(row["jumlah_murid_total"]),
                "jumlah_guru_total": int(row["jumlah_guru_total"]),
                "murid_per_sekolah": round(float(row["murid_per_sekolah"]), 2) if pd.notna(row["murid_per_sekolah"]) else 0.0,
                "murid_per_guru": round(float(row["murid_per_guru"]), 2) if pd.notna(row["murid_per_guru"]) else 0.0,
                "kategori": str(row["kategori"]),
                **needs,
            })
        simulator_payload[lv] = {
            "benchmarks": {
                "murid_per_sekolah": float(benchmarks["murid_per_sekolah"]),
                "murid_per_guru": float(benchmarks["murid_per_guru"]),
            },
            "regions": rows,
        }

    region_options = [item["nama_wilayah"] for item in simulator_payload["SMA"]["regions"]]
    requested_region = request.args.get("wilayah", "").strip()
    if requested_region in region_options:
        default_region = requested_region
    else:
        priority_candidates = [
            item for item in simulator_payload[level]["regions"]
            if item["kategori"] == "Prioritas tinjauan"
        ]
        if priority_candidates:
            priority_candidates.sort(key=lambda item: item["murid_per_sekolah"], reverse=True)
            default_region = priority_candidates[0]["nama_wilayah"]
        else:
            default_region = region_options[0] if region_options else ""

    gaps_sma = subdistrict_access_gaps("SMA")
    gaps_smk = subdistrict_access_gaps("SMK")
    equity_sma = equity_statistics(profiles, "SMA")
    equity_smk = equity_statistics(profiles, "SMK")
    period = str(profiles["periode_data"].iloc[0]) if not profiles.empty else MAP_ACCESSED_ON

    return render_template(
        "studio.html",
        page="studio",
        graph=graph,
        dataset_mode=dataset_mode,
        level=level,
        default_region=default_region,
        region_options=region_options,
        simulator_payload=simulator_payload,
        gaps_sma=gaps_sma,
        gaps_smk=gaps_smk,
        equity_sma=equity_sma,
        equity_smk=equity_smk,
        period=period,
        map_accessed_on=MAP_ACCESSED_ON,
        map_source_name=MAP_SOURCE_NAME,
        teacher_source_url=PTK_SOURCE_URL,
    )


@app.route("/laporan")
def policy_brief():
    """Printable 1-page evidence-based Policy Brief per kabupaten/kota"""
    profiles, dataset_mode = active_data()
    level_data = {}
    for lv in ("SMA", "SMK"):
        classified, benchmarks = classify_profiles(profiles, lv)
        level_data[lv] = (classified, benchmarks)

    sma_df = level_data["SMA"][0]
    region_options = sorted(sma_df["nama_wilayah"].astype(str).unique().tolist())

    region = request.args.get("wilayah", "").strip()
    if not region:
        priority_sma = sma_df[sma_df["kategori"] == "Prioritas tinjauan"].sort_values(
            "murid_per_sekolah", ascending=False
        )
        if not priority_sma.empty:
            region = str(priority_sma.iloc[0]["nama_wilayah"])
        elif "Kota Surabaya" in region_options:
            region = "Kota Surabaya"
        else:
            region = region_options[0]
    elif region not in region_options:
        abort(400)

    brief_levels = {}
    for lv in ("SMA", "SMK"):
        classified, benchmarks = level_data[lv]
        row_df = classified[classified["nama_wilayah"] == region]
        if row_df.empty:
            abort(404)
        row = row_df.iloc[0]
        needs = region_capacity_needs(row, benchmarks)
        mps = float(row["murid_per_sekolah"]) if pd.notna(row["murid_per_sekolah"]) else 0.0
        mpg = float(row["murid_per_guru"]) if pd.notna(row["murid_per_guru"]) else 0.0
        bench_s = float(benchmarks["murid_per_sekolah"])
        bench_g = float(benchmarks["murid_per_guru"])
        brief_levels[lv] = {
            "schools": int(row["jumlah_sekolah_total"]),
            "public_schools": int(row["jumlah_sekolah_negeri"]),
            "private_schools": int(row["jumlah_sekolah_swasta"]),
            "private_school_pct": float(row["porsi_sekolah_swasta_pct"]),
            "pupils": int(row["jumlah_murid_total"]),
            "teachers": int(row["jumlah_guru_total"]),
            "pupils_per_school": mps,
            "pupils_per_teacher": mpg,
            "bench_school": bench_s,
            "bench_teacher": bench_g,
            "school_delta_pct": (100.0 * (mps - bench_s) / bench_s) if bench_s > 0 else 0.0,
            "teacher_delta_pct": (100.0 * (mpg - bench_g) / bench_g) if bench_g > 0 else 0.0,
            "kategori": str(row["kategori"]),
            "alasan": str(row["alasan"]),
            **needs,
        }

    geo_region = geoportal_region_name(region)
    region_features = (
        filter_map_features("SMA", "Semua", geo_region)["features"]
        + filter_map_features("SMK", "Semua", geo_region)["features"]
    )
    region_features.sort(key=lambda item: int(item["properties"].get("murid") or 0), reverse=True)
    top_schools = [
        {
            "name": f["properties"].get("name", "-"),
            "jenjang": f["properties"].get("jenjang", "-"),
            "status": f["properties"].get("status", "-"),
            "kecamatan": f["properties"].get("kecamatan", "-"),
            "akreditasi": f["properties"].get("akreditasi", "-"),
            "murid": int(f["properties"].get("murid") or 0),
        }
        for f in region_features[:5]
    ]

    region_gaps = {
        lv: [gap for gap in subdistrict_access_gaps(lv)["gaps"] if gap["kabupaten"] == geo_region]
        for lv in ("SMA", "SMK")
    }
    period = str(profiles["periode_data"].iloc[0]) if not profiles.empty else MAP_ACCESSED_ON

    return render_template(
        "policy_brief.html",
        page="brief",
        graph=graph,
        dataset_mode=dataset_mode,
        region=region,
        region_options=region_options,
        brief_levels=brief_levels,
        top_schools=top_schools,
        region_gaps=region_gaps,
        period=period,
        generated_on=date.today().strftime("%d %b %Y"),
        map_accessed_on=MAP_ACCESSED_ON,
        map_source_name=MAP_SOURCE_NAME,
        teacher_source_url=PTK_SOURCE_URL,
    )


@app.route("/health")
def health():
    profiles, dataset_mode = active_data()
    ai_info = ai_assistant.get_provider_info()
    return {
        "ok": True,
        "profiles": len(profiles),
        "dataset_mode": dataset_mode,
        "neo4j_connected": graph.connected,
        "school_map_points": len(load_school_features()),
        "ai_assistant_available": ai_info["available"],
        "ai_provider": ai_info["provider"],
        "ai_model": ai_info["model"],
    }


@app.route("/api/chat", methods=["POST"])
def chat_with_assistant():
    """API endpoint for AI assistant chat"""
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON payload"}), 400
    user_message = str(data.get("message", "") or "").strip()
    conversation_history = data.get("history", [])
    if not isinstance(conversation_history, list):
        conversation_history = []
    
    if not user_message:
        return jsonify({"error": "Message is required"}), 400
    
    result = ai_assistant.chat(user_message, conversation_history)
    
    if result["error"]:
        return jsonify({"error": result["error"]}), 500
    
    return jsonify({"response": result["response"]})


@app.route("/api/peta")
def school_map_data():
    level = request.args.get("jenjang", "SMA").upper()
    status = request.args.get("status", "Semua")
    region = request.args.get("wilayah", "")
    search = request.args.get("q", "")
    try:
        features = filter_map_features(level, status, geoportal_region_name(region), search)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(features)


_WIKI_SCHOOL_STOPWORDS = {
    "sma", "smk", "sman", "smkn", "smas", "smks",
    "negeri", "swasta", "sekolah", "menengah", "atas", "kejuruan",
}


def _normalize_wiki_school_query(name: str) -> str:
    """Expand common Indonesian school abbreviations for Wikipedia search."""
    expanded = re.sub(r"\bSMAN\b", "SMA Negeri", name.strip(), flags=re.IGNORECASE)
    expanded = re.sub(r"\bSMKN\b", "SMK Negeri", expanded, flags=re.IGNORECASE)
    expanded = re.sub(r"\bSMAS\b", "SMA Swasta", expanded, flags=re.IGNORECASE)
    expanded = re.sub(r"\bSMKS\b", "SMK Swasta", expanded, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", expanded).strip()


def _wiki_title_matches_school(title: str, expanded_name: str, kabupaten: str = "") -> bool:
    """Ensure a Wikipedia page title genuinely refers to the requested school."""
    title_tokens = set(re.findall(r"[a-z0-9]+", title.lower()))
    name_tokens = re.findall(r"[a-z0-9]+", expanded_name.lower())
    if not title_tokens or not name_tokens:
        return False

    if "sma" in name_tokens and not (title_tokens & {"sma", "sman", "smas"}):
        return False
    if "smk" in name_tokens and not (title_tokens & {"smk", "smkn", "smks"}):
        return False

    numeric_tokens = {token for token in name_tokens if token.isdigit()}
    if numeric_tokens and not numeric_tokens.issubset(title_tokens):
        return False

    distinctive = [token for token in name_tokens if token not in _WIKI_SCHOOL_STOPWORDS]
    if not distinctive:
        return False

    matched_distinctive = sum(1 for token in set(distinctive) if token in title_tokens)
    required = min(2, len(set(distinctive)))
    if matched_distinctive < required:
        return False

    if len(set(distinctive)) == 1 and kabupaten:
        kab_tokens = [
            t for t in re.findall(r"[a-z0-9]+", kabupaten.lower())
            if t not in {"kab", "kabupaten", "kota"}
        ]
        if kab_tokens and not any(t in title_tokens for t in kab_tokens):
            return False

    return True


@lru_cache(maxsize=256)
def _fetch_school_photo(name: str, kabupaten: str = "") -> dict[str, str | None]:
    """Look up a school photo thumbnail on Indonesian Wikipedia (free, no API key)."""
    empty_result: dict[str, str | None] = {"photo_url": None, "source": None, "page_title": None}
    expanded_name = _normalize_wiki_school_query(name)
    if not expanded_name:
        return empty_result

    try:
        response = requests.get(
            "https://id.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "generator": "search",
                "gsrsearch": expanded_name,
                "gsrlimit": 3,
                "prop": "pageimages",
                "piprop": "thumbnail",
                "pithumbsize": 600,
                "format": "json",
            },
            headers={"User-Agent": "EduGraphJatim/1.0"},
            timeout=4,
        )
        if response.status_code != 200:
            return empty_result
        pages = (response.json().get("query") or {}).get("pages") or {}
        for page in sorted(pages.values(), key=lambda item: item.get("index", 999)):
            thumb_url = (page.get("thumbnail") or {}).get("source")
            title = str(page.get("title") or "").strip()
            if thumb_url and title and _wiki_title_matches_school(title, expanded_name, kabupaten):
                return {"photo_url": thumb_url, "source": "Wikipedia", "page_title": title}
    except Exception:
        return empty_result

    return empty_result


@app.route("/api/sekolah/foto")
def school_photo():
    """Lookup school photo from Wikipedia when available."""
    name = request.args.get("name", "").strip()
    kabupaten = request.args.get("kabupaten", "").strip()
    if not name:
        return jsonify({"photo_url": None, "source": None, "page_title": None})
    return jsonify(_fetch_school_photo(name, kabupaten))


@app.route("/api/peta/export")
def export_map_data():
    """Export filtered map data as GeoJSON or CSV"""
    level = request.args.get("jenjang", "SMA").upper()
    status = request.args.get("status", "Semua")
    region = request.args.get("wilayah", "")
    search = request.args.get("q", "")
    format_type = request.args.get("format", "geojson").lower()
    
    try:
        features = filter_map_features(level, status, geoportal_region_name(region), search)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    
    if format_type == "csv":
        # Export as CSV
        output = io.StringIO(newline="")
        writer = csv.writer(output)
        writer.writerow([
            "NPSN", "Nama Sekolah", "Status", "Jenjang", "Akreditasi", 
            "Jumlah Murid", "Kecamatan", "Kabupaten/Kota", "Latitude", "Longitude"
        ])
        for feature in features["features"]:
            props = feature["properties"]
            coords = feature["geometry"]["coordinates"]
            writer.writerow([
                props.get("npsn", ""),
                props.get("name", ""),
                props.get("status", ""),
                props.get("jenjang", ""),
                props.get("akreditasi", "-"),
                props.get("murid", ""),
                props.get("kecamatan", ""),
                props.get("kabupaten", ""),
                coords[1] if len(coords) > 1 else "",  # latitude
                coords[0] if len(coords) > 0 else "",  # longitude
            ])
        
        filename = f"peta_{level.lower()}_{status.lower()}"
        if region:
            filename += f"_{region.replace(' ', '_')}"
        filename += ".csv"
        
        return Response(
            "\ufeff" + output.getvalue(),
            mimetype="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    else:
        # Export as GeoJSON
        filename = f"peta_{level.lower()}_{status.lower()}"
        if region:
            filename += f"_{region.replace(' ', '_')}"
        filename += ".geojson"
        
        return Response(
            jsonify(features).get_data(as_text=True),
            mimetype="application/geo+json",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )


@app.template_filter("number")
def number(value):
    try:
        return f"{int(value):,}".replace(",", ".")
    except (ValueError, TypeError):
        return "-"


@app.template_filter("decimal")
def decimal(value):
    try:
        return f"{float(value):,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except (ValueError, TypeError):
        return "-"


if __name__ == "__main__":
    app.run(debug=True)
