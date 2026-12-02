#!/usr/bin/env python3
"""
Evaluasi Kualitas Data Spasial & Hasil Analisis — Proyek SIG Web Tahap 2
Tema: Pemetaan Persebaran Fasilitas Pendidikan Kota Medan (SDG 4, 9, 11)
Penyusun: M. Fikri Ramadhan Sembiring (NIM 241712027)

Script reprodusibel (hanya pustaka standar Python) untuk:
1. Menghitung akurasi posisi (RMSE_x, RMSE_y, RMSE_2D, CE90 vs toleransi 1:5.000,
   bias sistematis vs error acak, sigma, LE90 per sumbu, elips kesalahan 90%,
   statistik per strata, dan 5 residual terbesar).
2. Menghitung akurasi klasifikasi (Matriks Konfusi 4x4, OA, PA, UA, Omission,
   Commission, Expected Agreement P_e, Cohen's Kappa, kategori Landis & Koch).
3. Mengukur kelengkapan atribut, validitas format/domain/koordinat, duplikasi,
   ketepatan waktu, konsistensi topologi (sliver/gap/overlap), serta Skor Audit
   Berbobot 7 Dimensi.
4. Menyimpan hasil terstruktur ke data/ringkasan_qa.json.
5. Menghasilkan 3 grafik visualisasi vektor SVG ke docs/assets/.
"""

from __future__ import annotations

import csv
import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape


# ---------------------------------------------------------------------------
# Konstanta Proyek & Parameter Evaluasi Resmi (Panduan Proyek SIG Web Tahap 2)
# ---------------------------------------------------------------------------

SKALA_PETA_TARGET = 5000
SKALA_LABEL = "1:5.000"
TOLERANSI_MM = 0.5
TOLERANSI_CE90_M = TOLERANSI_MM * SKALA_PETA_TARGET / 1000.0  # 0.5 mm * 5000 = 2.50 m
FAKTOR_CE90 = 1.5175
FAKTOR_LE90 = 1.6449
FAKTOR_ELIPS_90 = 2.146

AMBANG_OA_PCT = 85.0
AMBANG_KAPPA = 0.80
AMBANG_COMPLETENESS_PCT = 95.0
TAHUN_TARGET = 2026

URUTAN_STRATA = [
    "Medan Pusat",
    "Medan Utara",
    "Medan Selatan",
    "Medan Timur-Barat",
]

URUTAN_KELAS = [
    "Kawasan Pendidikan",
    "Permukiman Padat",
    "Fasilitas Publik & RTH",
    "Komersial & Infrastruktur",
]

ATRIBUT_WAJIB_GEOJSON = [
    "id",
    "nama",
    "kategori",
    "jenjang",
    "jumlah_murid",
    "kecamatan",
    "akreditasi",
    "alamat",
    "sumber",
    "tahun_data",
]

DOMAIN_KATEGORI = {"Pendidikan", "Fasilitas Publik"}
DOMAIN_JENJANG = {"SD", "SMP", "SMA", "SMK", "Perguruan Tinggi", "Perpustakaan"}
DOMAIN_AKREDITASI = {"A", "B", "C", "Terverifikasi"}
BBOX_MEDAN = {
    "lon_min": 98.55,
    "lon_max": 98.80,
    "lat_min": 3.45,
    "lat_max": 3.85,
}


# ---------------------------------------------------------------------------
# Fungsi Utilitas & Klasifikasi Kategori
# ---------------------------------------------------------------------------


def kategori_landis_koch(kappa: float) -> str:
    """Mengembalikan kategori interpretasi Cohen's Kappa menurut Landis & Koch."""
    if kappa < 0.0:
        return "Poor"
    if kappa <= 0.20:
        return "Slight"
    if kappa <= 0.40:
        return "Fair"
    if kappa <= 0.60:
        return "Moderate"
    if kappa <= 0.80:
        return "Substantial"
    return "Almost Perfect"


def kategori_audit_berbobot(skor: float) -> tuple[str, str]:
    """Mengembalikan (kategori, rekomendasi_tindakan) sesuai tabel panduan."""
    if skor >= 85.0:
        return "Sangat Baik", "Layak dianalisis & dipublikasikan"
    if skor >= 70.0:
        return "Baik", "Analisis boleh dilakukan, catat keterbatasan"
    if skor >= 55.0:
        return "Cukup", "Perbaiki dimensi terlemah terlebih dahulu"
    return "Kurang", "Jangan dianalisis; ulangi akuisisi data"


def fmt_id(val: float, digits: int = 2) -> str:
    """Format angka desimal dengan koma (gaya Indonesia) untuk label grafik."""
    return f"{val:.{digits}f}".replace(".", ",")


# ---------------------------------------------------------------------------
# Bagian A: Evaluasi Akurasi Posisi (RMSE, CE90, Bias vs Acak, Non-Sirkular)
# ---------------------------------------------------------------------------


def evaluasi_akurasi_posisi(csv_path: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    rows: list[dict[str, Any]] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            dx = float(row["dx_m"])
            dy = float(row["dy_m"])
            err2d = float(row["error_2d_m"])
            rows.append(
                {
                    "id_titik": row["id_titik"].strip(),
                    "strata": row["strata"].strip(),
                    "kecamatan": row["kecamatan"].strip(),
                    "lon_obs": float(row["lon_obs"]),
                    "lat_obs": float(row["lat_obs"]),
                    "lon_ref": float(row["lon_ref"]),
                    "lat_ref": float(row["lat_ref"]),
                    "dx_m": dx,
                    "dy_m": dy,
                    "error_2d_m": err2d,
                    "metode_ground_truth": row["metode_ground_truth"].strip(),
                }
            )

    n = len(rows)
    if n == 0:
        raise ValueError("Dataset uji posisi kosong.")

    dxs = [r["dx_m"] for r in rows]
    dys = [r["dy_m"] for r in rows]
    errs = [r["error_2d_m"] for r in rows]

    rmse_x = math.sqrt(sum(dx * dx for dx in dxs) / n)
    rmse_y = math.sqrt(sum(dy * dy for dy in dys) / n)
    rmse_2d = math.sqrt(rmse_x**2 + rmse_y**2)
    ce90 = FAKTOR_CE90 * rmse_2d
    lulus_ce90 = ce90 <= TOLERANSI_CE90_M

    mean_dx = sum(dxs) / n
    mean_dy = sum(dys) / n
    mean_2d = math.sqrt(mean_dx**2 + mean_dy**2)

    sigma_x = math.sqrt(max(0.0, rmse_x**2 - mean_dx**2))
    sigma_y = math.sqrt(max(0.0, rmse_y**2 - mean_dy**2))
    sigma_2d = math.sqrt(sigma_x**2 + sigma_y**2)

    rasio_bias_x = abs(mean_dx) / rmse_x if rmse_x > 0 else 0.0
    rasio_bias_y = abs(mean_dy) / rmse_y if rmse_y > 0 else 0.0
    rasio_bias_2d = mean_2d / rmse_2d if rmse_2d > 0 else 0.0

    # Diagnosis bias sistematis vs error acak (ambang 0.5 sebagai batas dominasi)
    dominasi_error = "Bias Sistematis" if rasio_bias_2d >= 0.5 else "Error Acak"

    # Catatan non-sirkular: LE90 per sumbu & Elips Kesalahan 90%
    le90_x = FAKTOR_LE90 * sigma_x
    le90_y = FAKTOR_LE90 * sigma_y
    sigma_mayor = max(sigma_x, sigma_y)
    sigma_minor = min(sigma_x, sigma_y)
    rasio_sigma = sigma_mayor / sigma_minor if sigma_minor > 0 else 1.0
    semi_mayor_a = FAKTOR_ELIPS_90 * sigma_mayor
    semi_minor_b = FAKTOR_ELIPS_90 * sigma_minor
    asumsi_sirkular = rasio_sigma <= 1.25  # rasio ~1.0 menandakan distribusi sirkular

    titik_lebih_toleransi = sum(1 for e in errs if e > TOLERANSI_CE90_M)
    titik_memenuhi_toleransi = n - titik_lebih_toleransi

    # Statistik per strata
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        grouped[r["strata"]].append(r)

    per_strata: list[dict[str, Any]] = []
    for strata in URUTAN_STRATA:
        s_rows = grouped.get(strata, [])
        sn = len(s_rows)
        if sn == 0:
            continue
        s_dxs = [r["dx_m"] for r in s_rows]
        s_dys = [r["dy_m"] for r in s_rows]
        s_errs = [r["error_2d_m"] for r in s_rows]
        s_rmse_x = math.sqrt(sum(x * x for x in s_dxs) / sn)
        s_rmse_y = math.sqrt(sum(y * y for y in s_dys) / sn)
        s_rmse_2d = math.sqrt(s_rmse_x**2 + s_rmse_y**2)
        s_ce90 = FAKTOR_CE90 * s_rmse_2d
        s_over = sum(1 for e in s_errs if e > TOLERANSI_CE90_M)
        per_strata.append(
            {
                "strata": strata,
                "n": sn,
                "mean_dx_m": round(sum(s_dxs) / sn, 4),
                "mean_dy_m": round(sum(s_dys) / sn, 4),
                "rmse_x_m": round(s_rmse_x, 4),
                "rmse_y_m": round(s_rmse_y, 4),
                "rmse_2d_m": round(s_rmse_2d, 4),
                "ce90_m": round(s_ce90, 4),
                "max_error_2d_m": round(max(s_errs), 4),
                "titik_melebihi_toleransi_2_5m": s_over,
                "status_ce90": "Lulus" if s_ce90 <= TOLERANSI_CE90_M else "Tidak Lulus",
            }
        )

    # Top 5 titik dengan residual error_2d_m terbesar
    top5_rows = sorted(rows, key=lambda r: r["error_2d_m"], reverse=True)[:5]
    top_5_residual = [
        {
            "id_titik": r["id_titik"],
            "strata": r["strata"],
            "kecamatan": r["kecamatan"],
            "dx_m": round(r["dx_m"], 4),
            "dy_m": round(r["dy_m"], 4),
            "error_2d_m": round(r["error_2d_m"], 4),
            "metode_ground_truth": r["metode_ground_truth"],
        }
        for r in top5_rows
    ]

    metode_counts = dict(Counter(r["metode_ground_truth"] for r in rows))

    hasil = {
        "n": n,
        "skala_peta": SKALA_LABEL,
        "toleransi_ce90_m": round(TOLERANSI_CE90_M, 2),
        "rmse_x_m": round(rmse_x, 4),
        "rmse_y_m": round(rmse_y, 4),
        "rmse_2d_m": round(rmse_2d, 4),
        "ce90_m": round(ce90, 4),
        "status_ce90": "Lulus" if lulus_ce90 else "Tidak Lulus",
        "margin_toleransi_m": round(TOLERANSI_CE90_M - ce90, 4),
        "mean_dx_m": round(mean_dx, 4),
        "mean_dy_m": round(mean_dy, 4),
        "mean_2d_m": round(mean_2d, 4),
        "sigma_x_m": round(sigma_x, 4),
        "sigma_y_m": round(sigma_y, 4),
        "sigma_2d_m": round(sigma_2d, 4),
        "rasio_bias_x": round(rasio_bias_x, 4),
        "rasio_bias_y": round(rasio_bias_y, 4),
        "rasio_bias_2d": round(rasio_bias_2d, 4),
        "dominasi_error": dominasi_error,
        "le90_x_m": round(le90_x, 4),
        "le90_y_m": round(le90_y, 4),
        "non_sirkular": {
            "sigma_mayor_m": round(sigma_mayor, 4),
            "sigma_minor_m": round(sigma_minor, 4),
            "sumbu_mayor": "X (Timur-Barat)" if sigma_x >= sigma_y else "Y (Utara-Selatan)",
            "rasio_sigma_mayor_minor": round(rasio_sigma, 4),
            "asumsi_sirkular_terpenuhi": asumsi_sirkular,
            "elips_kesalahan_90": {
                "faktor_elips": FAKTOR_ELIPS_90,
                "semi_mayor_a_m": round(semi_mayor_a, 4),
                "semi_minor_b_m": round(semi_minor_b, 4),
            },
        },
        "ringkasan_residual": {
            "min_error_2d_m": round(min(errs), 4),
            "max_error_2d_m": round(max(errs), 4),
            "mean_error_2d_m": round(statistics.mean(errs), 4),
            "median_error_2d_m": round(statistics.median(errs), 4),
            "titik_memenuhi_toleransi": titik_memenuhi_toleransi,
            "titik_melebihi_toleransi": titik_lebih_toleransi,
            "persentase_memenuhi_toleransi": round((titik_memenuhi_toleransi / n) * 100.0, 2),
        },
        "komposisi_ground_truth": metode_counts,
        "per_strata": per_strata,
        "top_5_residual_terbesar": top_5_residual,
    }
    return hasil, rows


# ---------------------------------------------------------------------------
# Bagian B: Evaluasi Akurasi Klasifikasi (Matriks Konfusi & Cohen's Kappa)
# ---------------------------------------------------------------------------


def evaluasi_akurasi_klasifikasi(csv_path: Path) -> tuple[dict[str, Any], dict[str, int]]:
    rows: list[dict[str, Any]] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(
                {
                    "id_poligon": row["id_poligon"].strip(),
                    "strata": row["strata"].strip(),
                    "kecamatan": row["kecamatan"].strip(),
                    "kelas_referensi": row["kelas_referensi"].strip(),
                    "kelas_klasifikasi": row["kelas_klasifikasi"].strip(),
                    "luas_ha": float(row["luas_ha"]),
                    "sliver_error": int(row["sliver_error"]),
                    "gap_error": int(row["gap_error"]),
                    "overlap_error": int(row["overlap_error"]),
                    "sumber_ground_truth": row["sumber_ground_truth"].strip(),
                }
            )

    n_total = len(rows)
    if n_total == 0:
        raise ValueError("Dataset uji klasifikasi kosong.")

    k = len(URUTAN_KELAS)
    idx_map = {kelas: idx for idx, kelas in enumerate(URUTAN_KELAS)}
    matriks = [[0 for _ in range(k)] for _ in range(k)]

    for r in rows:
        i = idx_map[r["kelas_referensi"]]
        j = idx_map[r["kelas_klasifikasi"]]
        matriks[i][j] += 1

    total_baris = [sum(matriks[i]) for i in range(k)]  # R_i
    total_kolom = [sum(matriks[i][j] for i in range(k)) for j in range(k)]  # C_i
    diagonal_benar = sum(matriks[i][i] for i in range(k))

    po = diagonal_benar / n_total
    oa_pct = po * 100.0
    pe = sum(total_baris[i] * total_kolom[i] for i in range(k)) / (n_total * n_total)
    kappa = (po - pe) / (1.0 - pe) if (1.0 - pe) > 0 else 0.0
    kat_kappa = kategori_landis_koch(kappa)

    metrik_per_kelas: list[dict[str, Any]] = []
    for i, kelas in enumerate(URUTAN_KELAS):
        m_ii = matriks[i][i]
        r_i = total_baris[i]
        c_i = total_kolom[i]
        pa = (m_ii / r_i) * 100.0 if r_i > 0 else 0.0
        ua = (m_ii / c_i) * 100.0 if c_i > 0 else 0.0
        metrik_per_kelas.append(
            {
                "kelas": kelas,
                "benar_diagonal": m_ii,
                "total_referensi_R": r_i,
                "total_klasifikasi_C": c_i,
                "producers_accuracy_pct": round(pa, 2),
                "omission_error_pct": round(100.0 - pa, 2),
                "users_accuracy_pct": round(ua, 2),
                "commission_error_pct": round(100.0 - ua, 2),
            }
        )

    # Ringkasan akurasi per strata
    per_strata_cls: list[dict[str, Any]] = []
    for strata in URUTAN_STRATA:
        s_rows = [r for r in rows if r["strata"] == strata]
        sn = len(s_rows)
        s_ok = sum(1 for r in s_rows if r["kelas_referensi"] == r["kelas_klasifikasi"])
        per_strata_cls.append(
            {
                "strata": strata,
                "n": sn,
                "benar": s_ok,
                "salah": sn - s_ok,
                "oa_pct": round((s_ok / sn) * 100.0, 2) if sn > 0 else 0.0,
            }
        )

    matriks_berlabel = {
        URUTAN_KELAS[i]: {URUTAN_KELAS[j]: matriks[i][j] for j in range(k)}
        for i in range(k)
    }

    topologi = {
        "jumlah_poligon": n_total,
        "sliver_error": sum(r["sliver_error"] for r in rows),
        "gap_error": sum(r["gap_error"] for r in rows),
        "overlap_error": sum(r["overlap_error"] for r in rows),
    }
    topologi["total_error_topologi"] = (
        topologi["sliver_error"] + topologi["gap_error"] + topologi["overlap_error"]
    )

    hasil_klasifikasi = {
        "n_sampel": n_total,
        "kelas": URUTAN_KELAS,
        "matriks_konfusi": matriks,
        "matriks_konfusi_berlabel": matriks_berlabel,
        "total_baris_referensi": total_baris,
        "total_kolom_klasifikasi": total_kolom,
        "total_benar": diagonal_benar,
        "total_salah": n_total - diagonal_benar,
        "overall_accuracy_prop": round(po, 4),
        "overall_accuracy_pct": round(oa_pct, 2),
        "ambang_oa_pct": AMBANG_OA_PCT,
        "status_oa": "Lulus" if oa_pct >= AMBANG_OA_PCT else "Tidak Lulus",
        "expected_agreement_pe": round(pe, 4),
        "kappa": round(kappa, 4),
        "ambang_kappa": AMBANG_KAPPA,
        "status_kappa": "Lulus" if kappa >= AMBANG_KAPPA else "Tidak Lulus",
        "kategori_kappa": kat_kappa,
        "metrik_per_kelas": metrik_per_kelas,
        "per_strata": per_strata_cls,
    }
    return hasil_klasifikasi, topologi


# ---------------------------------------------------------------------------
# Bagian C: Kelengkapan, Validitas, Ketepatan Waktu, Keunikan & Topologi
# ---------------------------------------------------------------------------


def evaluasi_kelengkapan_dan_topologi(
    geojson_path: Path, topologi_poligon: dict[str, int]
) -> dict[str, Any]:
    with geojson_path.open("r", encoding="utf-8-sig") as f:
        gj = json.load(f)

    features = gj.get("features", [])
    n_fitur = len(features)
    if n_fitur == 0:
        raise ValueError("Dataset fasilitas.geojson tidak memiliki fitur.")

    total_sel_wajib = n_fitur * len(ATRIBUT_WAJIB_GEOJSON)
    sel_terisi = 0
    fitur_valid = 0
    fitur_tahun_terbaru = 0
    pelanggaran_validitas: list[str] = []

    ids: list[str] = []
    namas: list[str] = []
    koords: list[tuple[float, float]] = []

    for idx, feat in enumerate(features, start=1):
        props = feat.get("properties", {}) or {}
        geom = feat.get("geometry", {}) or {}
        coords = geom.get("coordinates", [])

        # 1. Completeness atribut wajib
        for attr in ATRIBUT_WAJIB_GEOJSON:
            val = props.get(attr)
            if val is not None and str(val).strip() != "":
                sel_terisi += 1

        # 2. Validitas format, domain & rentang koordinat Kota Medan
        is_valid = True
        fid = str(props.get("id", "")).strip()
        nama = str(props.get("nama", "")).strip()
        kategori = str(props.get("kategori", "")).strip()
        jenjang = str(props.get("jenjang", "")).strip()
        akreditasi = str(props.get("akreditasi", "")).strip()
        jumlah_murid = props.get("jumlah_murid")
        tahun_data = props.get("tahun_data")

        if not fid.startswith("EDU-"):
            is_valid = False
            pelanggaran_validitas.append(f"Fitur #{idx}: format id tidak valid ({fid})")
        if kategori not in DOMAIN_KATEGORI:
            is_valid = False
            pelanggaran_validitas.append(f"{fid}: kategori di luar domain ({kategori})")
        if jenjang not in DOMAIN_JENJANG:
            is_valid = False
            pelanggaran_validitas.append(f"{fid}: jenjang di luar domain ({jenjang})")
        if akreditasi not in DOMAIN_AKREDITASI:
            is_valid = False
            pelanggaran_validitas.append(f"{fid}: akreditasi di luar domain ({akreditasi})")
        if not isinstance(jumlah_murid, (int, float)) or jumlah_murid <= 0:
            is_valid = False
            pelanggaran_validitas.append(f"{fid}: jumlah_murid tidak valid ({jumlah_murid})")
        if not isinstance(tahun_data, int) or not (2000 <= tahun_data <= 2030):
            is_valid = False
            pelanggaran_validitas.append(f"{fid}: tahun_data tidak valid ({tahun_data})")
        if tahun_data == TAHUN_TARGET:
            fitur_tahun_terbaru += 1

        if (
            geom.get("type") != "Point"
            or not isinstance(coords, list)
            or len(coords) < 2
            or not isinstance(coords[0], (int, float))
            or not isinstance(coords[1], (int, float))
        ):
            is_valid = False
            pelanggaran_validitas.append(f"{fid}: geometri Point tidak valid")
        else:
            lon, lat = float(coords[0]), float(coords[1])
            if not (
                BBOX_MEDAN["lon_min"] <= lon <= BBOX_MEDAN["lon_max"]
                and BBOX_MEDAN["lat_min"] <= lat <= BBOX_MEDAN["lat_max"]
            ):
                is_valid = False
                pelanggaran_validitas.append(
                    f"{fid}: koordinat ({lon}, {lat}) di luar wilayah Kota Medan"
                )
            koords.append((round(lon, 6), round(lat, 6)))

        if is_valid:
            fitur_valid += 1

        ids.append(fid)
        namas.append(nama.lower())

    completeness_pct = (sel_terisi / total_sel_wajib) * 100.0
    validitas_pct = (fitur_valid / n_fitur) * 100.0
    persen_mutakhir = (fitur_tahun_terbaru / n_fitur) * 100.0

    dup_id = len(ids) - len(set(ids))
    dup_nama = len(namas) - len(set(namas))
    dup_koord = len(koords) - len(set(koords))
    total_duplikasi = dup_id + dup_nama + dup_koord

    distribusi_jenjang = dict(Counter(str(f["properties"]["jenjang"]) for f in features))
    distribusi_kategori = dict(Counter(str(f["properties"]["kategori"]) for f in features))

    return {
        "jumlah_fitur_geojson": n_fitur,
        "atribut_wajib": ATRIBUT_WAJIB_GEOJSON,
        "total_sel_wajib": total_sel_wajib,
        "sel_terisi": sel_terisi,
        "completeness_pct": round(completeness_pct, 2),
        "ambang_completeness_pct": AMBANG_COMPLETENESS_PCT,
        "status_completeness": "Lulus" if completeness_pct >= AMBANG_COMPLETENESS_PCT else "Tidak Lulus",
        "fitur_valid": fitur_valid,
        "validitas_pct": round(validitas_pct, 2),
        "pelanggaran_validitas": pelanggaran_validitas,
        "ketepatan_waktu": {
            "tahun_target": TAHUN_TARGET,
            "fitur_tahun_terbaru": fitur_tahun_terbaru,
            "persentase_mutakhir": round(persen_mutakhir, 2),
        },
        "duplikasi": {
            "duplikat_id": dup_id,
            "duplikat_nama": dup_nama,
            "duplikat_koordinat": dup_koord,
            "total_duplikasi": total_duplikasi,
        },
        "topologi_poligon": topologi_poligon,
        "total_error_topologi": topologi_poligon["total_error_topologi"],
        "status_topologi": "Lulus" if topologi_poligon["total_error_topologi"] == 0 else "Tidak Lulus",
        "distribusi_kategori": distribusi_kategori,
        "distribusi_jenjang": distribusi_jenjang,
    }


# ---------------------------------------------------------------------------
# Bagian D: Skor Audit Kualitas Berbobot (7 Dimensi Resmi Panduan)
# ---------------------------------------------------------------------------


def hitung_audit_7_dimensi(
    pos: dict[str, Any], cls: dict[str, Any], topo: dict[str, Any]
) -> dict[str, Any]:
    # 1. Akurasi (Bobot 25%): rata-rata objektif 3 komponen (CE90, OA, Kappa)
    ce90 = pos["ce90_m"]
    tol = pos["toleransi_ce90_m"]
    if ce90 <= tol:
        skor_ce90 = 90.0 + 10.0 * (1.0 - ce90 / tol)
    else:
        skor_ce90 = max(0.0, 90.0 * (tol / ce90))
    skor_oa = cls["overall_accuracy_pct"]
    skor_kappa = cls["kappa"] * 100.0
    skor_akurasi = (skor_ce90 + skor_oa + skor_kappa) / 3.0

    # 2. Kelengkapan (Bobot 20%): completeness_pct
    skor_kelengkapan = topo["completeness_pct"]

    # 3. Konsistensi (Bobot 15%): 0 error topologi = 100
    n_pol = topo["topologi_poligon"]["jumlah_poligon"]
    err_topo = topo["total_error_topologi"]
    skor_konsistensi = max(0.0, 100.0 * (1.0 - err_topo / n_pol)) if n_pol > 0 else 0.0

    # 4. Validitas (Bobot 15%): validitas_pct
    skor_validitas = topo["validitas_pct"]

    # 5. Presisi (Bobot 10%): ketersebaran sigma_2d terhadap batas teoritis
    #    sigma_2d_max = toleransi_ce90 / 1.5175 (1.6474 m) digabung proporsi titik <= 2.50 m
    sigma_2d = pos["sigma_2d_m"]
    sigma_2d_batas = tol / FAKTOR_CE90
    if sigma_2d <= sigma_2d_batas:
        skor_dispersi_sigma = 85.0 + 15.0 * (1.0 - sigma_2d / sigma_2d_batas)
    else:
        skor_dispersi_sigma = max(0.0, 85.0 * (sigma_2d_batas / sigma_2d))
    persen_dalam_tol = pos["ringkasan_residual"]["persentase_memenuhi_toleransi"]
    skor_presisi = 0.5 * skor_dispersi_sigma + 0.5 * persen_dalam_tol

    # 6. Ketepatan Waktu (Bobot 10%): persentase fitur tahun 2026
    skor_waktu = topo["ketepatan_waktu"]["persentase_mutakhir"]

    # 7. Keunikan (Bobot 5%): 0 duplikasi = 100
    n_fitur = topo["jumlah_fitur_geojson"]
    tot_dup = topo["duplikasi"]["total_duplikasi"]
    skor_keunikan = max(0.0, 100.0 * (1.0 - tot_dup / n_fitur)) if n_fitur > 0 else 0.0

    dimensi_specs = [
        {
            "nama": "Akurasi",
            "bobot_pct": 25,
            "skor": round(skor_akurasi, 2),
            "ambang": "CE90 <= 2,50 m; OA >= 85%; Kappa >= 0,80",
            "status": (
                "Lulus"
                if (
                    pos["status_ce90"] == "Lulus"
                    and cls["status_oa"] == "Lulus"
                    and cls["status_kappa"] == "Lulus"
                )
                else "Perlu Perbaikan"
            ),
            "formula_dasar": (
                "Rata-rata 3 komponen: Skor_CE90 (90 + 10*(1 - CE90/2,50) = "
                f"{skor_ce90:.2f}), OA ({skor_oa:.2f}), dan Kappa*100 ({skor_kappa:.2f})"
            ),
            "ringkasan": (
                f"CE90 = {ce90:.4f} m, OA = {skor_oa:.2f}%, Kappa = {cls['kappa']:.4f} "
                f"({cls['kategori_kappa']})"
            ),
        },
        {
            "nama": "Kelengkapan",
            "bobot_pct": 20,
            "skor": round(skor_kelengkapan, 2),
            "ambang": ">= 95% atribut wajib terisi",
            "status": topo["status_completeness"],
            "formula_dasar": "Completeness ratio = (sel wajib terisi / total sel wajib) * 100%",
            "ringkasan": (
                f"{topo['sel_terisi']}/{topo['total_sel_wajib']} sel wajib terisi "
                f"({topo['completeness_pct']:.2f}%)"
            ),
        },
        {
            "nama": "Konsistensi",
            "bobot_pct": 15,
            "skor": round(skor_konsistensi, 2),
            "ambang": "0 error topologi (sliver, gap, overlap)",
            "status": topo["status_topologi"],
            "formula_dasar": "100 * (1 - total_error_topologi / jumlah_poligon)",
            "ringkasan": (
                f"0 sliver, 0 gap, 0 overlap pada {n_pol} poligon uji"
                if err_topo == 0
                else f"{err_topo} error topologi terdeteksi"
            ),
        },
        {
            "nama": "Validitas",
            "bobot_pct": 15,
            "skor": round(skor_validitas, 2),
            "ambang": "100% format, domain & batas koordinat Kota Medan valid",
            "status": "Lulus" if topo["validitas_pct"] == 100.0 else "Perlu Perbaikan",
            "formula_dasar": "(fitur memenuhi seluruh aturan format, domain & bbox / total fitur) * 100%",
            "ringkasan": (
                f"{topo['fitur_valid']}/{n_fitur} fitur valid ({topo['validitas_pct']:.2f}%)"
            ),
        },
        {
            "nama": "Presisi",
            "bobot_pct": 10,
            "skor": round(skor_presisi, 2),
            "ambang": f"sigma_2D <= {sigma_2d_batas:.2f} m (batas CE90 2,50 m) & ketersebaran homogen",
            "status": "Lulus" if sigma_2d <= sigma_2d_batas else "Perlu Perbaikan",
            "formula_dasar": (
                "0,5 * Skor_Dispersi_Sigma (85 + 15*(1 - sigma_2D/1,6474) = "
                f"{skor_dispersi_sigma:.2f}) + 0,5 * Persen_Titik_<=2,5m ({persen_dalam_tol:.2f}%)"
            ),
            "ringkasan": (
                f"sigma_2D = {sigma_2d:.4f} m (rasio sigma_mayor/minor = "
                f"{pos['non_sirkular']['rasio_sigma_mayor_minor']:.4f}), "
                f"{pos['ringkasan_residual']['titik_memenuhi_toleransi']}/{pos['n']} titik <= 2,50 m"
            ),
        },
        {
            "nama": "Ketepatan Waktu",
            "bobot_pct": 10,
            "skor": round(skor_waktu, 2),
            "ambang": f"Data tahun terbaru ({TAHUN_TARGET})",
            "status": "Lulus" if skor_waktu == 100.0 else "Perlu Perbaikan",
            "formula_dasar": f"(fitur dengan tahun_data == {TAHUN_TARGET} / total fitur) * 100%",
            "ringkasan": (
                f"{topo['ketepatan_waktu']['fitur_tahun_terbaru']}/{n_fitur} fitur "
                f"bertahun {TAHUN_TARGET} ({skor_waktu:.2f}%)"
            ),
        },
        {
            "nama": "Keunikan",
            "bobot_pct": 5,
            "skor": round(skor_keunikan, 2),
            "ambang": "0 duplikasi ID, nama, atau koordinat",
            "status": "Lulus" if tot_dup == 0 else "Perlu Perbaikan",
            "formula_dasar": "100 * (1 - total_duplikasi / total_fitur)",
            "ringkasan": (
                f"{tot_dup} duplikasi (ID: {topo['duplikasi']['duplikat_id']}, "
                f"Nama: {topo['duplikasi']['duplikat_nama']}, "
                f"Koordinat: {topo['duplikasi']['duplikat_koordinat']})"
            ),
        },
    ]

    skor_total = 0.0
    for d in dimensi_specs:
        kontribusi = d["skor"] * (d["bobot_pct"] / 100.0)
        d["kontribusi_terbobot"] = round(kontribusi, 2)
        skor_total += kontribusi

    skor_total_round = round(skor_total, 2)
    kategori, rekomendasi = kategori_audit_berbobot(skor_total_round)

    return {
        "dimensi": dimensi_specs,
        "total_bobot_pct": sum(d["bobot_pct"] for d in dimensi_specs),
        "skor_total": skor_total_round,
        "kategori": kategori,
        "rekomendasi_tindakan": rekomendasi,
    }


# ---------------------------------------------------------------------------
# Bagian E: Generator Grafik Vektor SVG Profesional (Tanpa Dependensi Eksternal)
# ---------------------------------------------------------------------------


def svg_header(width: int, height: int, title: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-label="{xml_escape(title)}">\n'
        f"  <title>{xml_escape(title)}</title>\n"
        f"  <defs>\n"
        f'    <style>\n'
        f'      text {{ font-family: "Segoe UI", system-ui, -apple-system, sans-serif; }}\n'
        f"    </style>\n"
        f"  </defs>\n"
        f'  <rect x="0" y="0" width="{width}" height="{height}" rx="12" '
        f'fill="#ffffff" stroke="#cbd5e1" stroke-width="1.5"/>\n'
    )


def buat_svg_residual_posisi(
    output_path: Path, pos: dict[str, Any], rows: list[dict[str, Any]]
) -> None:
    """Scatter plot residual dx vs dy per strata dengan CE90, Toleransi 2,50 m, dan centroid."""
    w, h = 960, 660
    plot_x, plot_y, plot_size = 86, 98, 492  # kotak sempurna agar lingkaran tak terdistorsi
    lim = 3.0  # sumbu -3.0 sampai +3.0 meter

    def sx(val: float) -> float:
        return plot_x + ((val + lim) / (2 * lim)) * plot_size

    def sy(val: float) -> float:
        return plot_y + ((lim - val) / (2 * lim)) * plot_size

    px_per_m = plot_size / (2 * lim)

    strata_style = {
        "Medan Pusat": ("#0284c7", "#e0f2fe"),
        "Medan Utara": ("#dc2626", "#fee2e2"),
        "Medan Selatan": ("#059669", "#d1fae5"),
        "Medan Timur-Barat": ("#d97706", "#fef3c7"),
    }

    parts = [
        svg_header(
            w,
            h,
            "Sebaran Residual Akurasi Posisi (dx vs dy) Kota Medan — Proyek SIG Web Tahap 2",
        )
    ]

    # Judul & Subjudul
    parts.append(
        '  <text x="32" y="42" font-size="20" font-weight="700" fill="#0f172a">'
        "Sebaran Residual Akurasi Posisi (dX vs dY) — Kota Medan</text>\n"
        '  <text x="32" y="66" font-size="13" fill="#475569">'
        f"n = {pos['n']} Independent Check Points (Stratified Random Sampling) | "
        f"Skala Target {pos['skala_peta']} | Toleransi CE90 &#8804; {fmt_id(pos['toleransi_ce90_m'], 2)} m"
        "</text>\n"
    )

    # Latar area plot
    parts.append(
        f'  <rect x="{plot_x}" y="{plot_y}" width="{plot_size}" height="{plot_size}" '
        f'fill="#f8fafc" stroke="#94a3b8" stroke-width="1.2"/>\n'
    )

    # Grid & Ticks (-3 sampai +3, step 0.5)
    for k in range(-6, 7):
        val = k * 0.5
        gx = sx(val)
        gy = sy(val)
        is_zero = abs(val) < 1e-9
        is_major = k % 2 == 0
        stroke = "#475569" if is_zero else ("#cbd5e1" if is_major else "#e2e8f0")
        sw = "1.4" if is_zero else ("0.9" if is_major else "0.6")
        parts.append(
            f'  <line x1="{gx:.1f}" y1="{plot_y}" x2="{gx:.1f}" y2="{plot_y + plot_size}" '
            f'stroke="{stroke}" stroke-width="{sw}"/>\n'
        )
        parts.append(
            f'  <line x1="{plot_x}" y1="{gy:.1f}" x2="{plot_x + plot_size}" y2="{gy:.1f}" '
            f'stroke="{stroke}" stroke-width="{sw}"/>\n'
        )
        if is_major:
            lbl = f"{int(val):+d}" if val != 0 else "0"
            parts.append(
                f'  <text x="{gx:.1f}" y="{plot_y + plot_size + 20}" text-anchor="middle" '
                f'font-size="11.5" fill="#334155">{lbl}</text>\n'
            )
            parts.append(
                f'  <text x="{plot_x - 10}" y="{gy + 4:.1f}" text-anchor="end" '
                f'font-size="11.5" fill="#334155">{lbl}</text>\n'
            )

    # Label Sumbu
    parts.append(
        f'  <text x="{plot_x + plot_size / 2:.1f}" y="{plot_y + plot_size + 46}" '
        f'text-anchor="middle" font-size="13" font-weight="600" fill="#0f172a">'
        "Residual Sumbu Timur-Barat, dX (meter)</text>\n"
    )
    parts.append(
        f'  <text x="26" y="{plot_y + plot_size / 2:.1f}" text-anchor="middle" '
        f'font-size="13" font-weight="600" fill="#0f172a" '
        f'transform="rotate(-90 26 {plot_y + plot_size / 2:.1f})">'
        "Residual Sumbu Utara-Selatan, dY (meter)</text>\n"
    )

    cx0, cy0 = sx(0.0), sy(0.0)

    # Lingkaran Toleransi 2,50 m
    r_tol = pos["toleransi_ce90_m"] * px_per_m
    parts.append(
        f'  <circle cx="{cx0:.1f}" cy="{cy0:.1f}" r="{r_tol:.1f}" '
        f'fill="rgba(220,38,38,0.03)" stroke="#dc2626" stroke-width="2" stroke-dasharray="7 5"/>\n'
    )
    # Label Toleransi di kuadran kiri-atas lingkaran
    tx_tol = cx0 - r_tol * math.cos(math.radians(48))
    ty_tol = cy0 - r_tol * math.sin(math.radians(48)) - 7
    parts.append(
        f'  <rect x="{tx_tol - 78:.1f}" y="{ty_tol - 13:.1f}" width="156" height="19" rx="4" '
        f'fill="#ffffff" fill-opacity="0.92" stroke="#fca5a5" stroke-width="0.8"/>\n'
        f'  <text x="{tx_tol:.1f}" y="{ty_tol:.1f}" text-anchor="middle" '
        f'font-size="11" font-weight="700" fill="#b91c1c">Toleransi = {fmt_id(pos["toleransi_ce90_m"], 2)} m</text>\n'
    )

    # Lingkaran CE90
    r_ce90 = pos["ce90_m"] * px_per_m
    parts.append(
        f'  <circle cx="{cx0:.1f}" cy="{cy0:.1f}" r="{r_ce90:.1f}" '
        f'fill="rgba(79,70,229,0.06)" stroke="#4f46e5" stroke-width="2.2"/>\n'
    )
    tx_ce = cx0 + r_ce90 * math.cos(math.radians(52))
    ty_ce = cy0 - r_ce90 * math.sin(math.radians(52)) - 6
    parts.append(
        f'  <rect x="{tx_ce - 64:.1f}" y="{ty_ce - 13:.1f}" width="128" height="19" rx="4" '
        f'fill="#ffffff" fill-opacity="0.92" stroke="#c7d2fe" stroke-width="0.8"/>\n'
        f'  <text x="{tx_ce:.1f}" y="{ty_ce:.1f}" text-anchor="middle" '
        f'font-size="11" font-weight="700" fill="#4338ca">CE90 = {fmt_id(pos["ce90_m"], 3)} m</text>\n'
    )

    # Titik-titik residual per strata
    for r in rows:
        px = sx(r["dx_m"])
        py = sy(r["dy_m"])
        color, _ = strata_style.get(r["strata"], ("#334155", "#f1f5f9"))
        is_over = r["error_2d_m"] > pos["toleransi_ce90_m"]
        rad = 6.2 if is_over else 4.8
        stroke_c = "#0f172a" if is_over else "#ffffff"
        sw = "2" if is_over else "1.2"
        parts.append(
            f'  <circle cx="{px:.1f}" cy="{py:.1f}" r="{rad}" fill="{color}" '
            f'fill-opacity="0.88" stroke="{stroke_c}" stroke-width="{sw}"/>\n'
        )

    # Anotasi titik outlier (> 2.50 m)
    for r in rows:
        if r["error_2d_m"] > pos["toleransi_ce90_m"]:
            px = sx(r["dx_m"])
            py = sy(r["dy_m"])
            parts.append(
                f'  <line x1="{px - 6:.1f}" y1="{py - 6:.1f}" x2="{px - 34:.1f}" y2="{py - 26:.1f}" '
                f'stroke="#991b1b" stroke-width="1.2"/>\n'
                f'  <rect x="{px - 144:.1f}" y="{py - 46:.1f}" width="134" height="22" rx="4" '
                f'fill="#fef2f2" stroke="#dc2626" stroke-width="1"/>\n'
                f'  <text x="{px - 77:.1f}" y="{py - 31:.1f}" text-anchor="middle" '
                f'font-size="10.5" font-weight="700" fill="#991b1b">'
                f'{xml_escape(r["id_titik"])}: {fmt_id(r["error_2d_m"], 2)} m (&gt;2,50 m)</text>\n'
            )

    # Titik Centroid Mean(dx, dy) — diamond emas berbingkai gelap
    mx = sx(pos["mean_dx_m"])
    my = sy(pos["mean_dy_m"])
    d_sz = 7.5
    parts.append(
        f'  <polygon points="{mx:.1f},{my - d_sz:.1f} {mx + d_sz:.1f},{my:.1f} '
        f'{mx:.1f},{my + d_sz:.1f} {mx - d_sz:.1f},{my:.1f}" '
        f'fill="#facc15" stroke="#0f172a" stroke-width="2"/>\n'
        f'  <line x1="{mx + 7:.1f}" y1="{my + 7:.1f}" x2="{mx + 26:.1f}" y2="{my + 26:.1f}" '
        f'stroke="#0f172a" stroke-width="1.1"/>\n'
        f'  <rect x="{mx + 22:.1f}" y="{my + 20:.1f}" width="150" height="22" rx="4" '
        f'fill="#fefce8" stroke="#ca8a04" stroke-width="1"/>\n'
        f'  <text x="{mx + 97:.1f}" y="{my + 35:.1f}" text-anchor="middle" '
        f'font-size="10.5" font-weight="700" fill="#854d0e">'
        f'Centroid ({fmt_id(pos["mean_dx_m"], 3)}; {fmt_id(pos["mean_dy_m"], 3)})</text>\n'
    )

    # Sidebar Kanan: Legenda & Ringkasan Metrik
    sx_card = 610
    card_w = 320

    # Kartu 1: Legenda Strata & Referensi
    parts.append(
        f'  <rect x="{sx_card}" y="{plot_y}" width="{card_w}" height="218" rx="10" '
        f'fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.1"/>\n'
        f'  <text x="{sx_card + 16}" y="{plot_y + 26}" font-size="13.5" font-weight="700" fill="#0f172a">'
        "Legenda Strata &amp; Batas Uji</text>\n"
    )
    ly = plot_y + 52
    for strata in URUTAN_STRATA:
        color, _ = strata_style[strata]
        parts.append(
            f'  <circle cx="{sx_card + 24}" cy="{ly - 4}" r="5.5" fill="{color}" stroke="#ffffff" stroke-width="1.2"/>\n'
            f'  <text x="{sx_card + 38}" y="{ly}" font-size="12" fill="#1e293b">{xml_escape(strata)} (n = 15)</text>\n'
        )
        ly += 24

    # Item lingkaran CE90, toleransi, centroid
    parts.append(
        f'  <line x1="{sx_card + 16}" y1="{ly - 4}" x2="{sx_card + 34}" y2="{ly - 4}" '
        f'stroke="#4f46e5" stroke-width="2.5"/>\n'
        f'  <text x="{sx_card + 42}" y="{ly}" font-size="12" fill="#1e293b">'
        f'Lingkaran CE90 ({fmt_id(pos["ce90_m"], 3)} m)</text>\n'
    )
    ly += 22
    parts.append(
        f'  <line x1="{sx_card + 16}" y1="{ly - 4}" x2="{sx_card + 34}" y2="{ly - 4}" '
        f'stroke="#dc2626" stroke-width="2" stroke-dasharray="5 3"/>\n'
        f'  <text x="{sx_card + 42}" y="{ly}" font-size="12" fill="#1e293b">'
        f'Batas Toleransi 1:5.000 ({fmt_id(pos["toleransi_ce90_m"], 2)} m)</text>\n'
    )
    ly += 22
    parts.append(
        f'  <polygon points="{sx_card + 25},{ly - 10} {sx_card + 31},{ly - 4} '
        f'{sx_card + 25},{ly + 2} {sx_card + 19},{ly - 4}" '
        f'fill="#facc15" stroke="#0f172a" stroke-width="1.5"/>\n'
        f'  <text x="{sx_card + 42}" y="{ly}" font-size="12" fill="#1e293b">'
        "Centroid Mean(dX, dY)</text>\n"
    )

    # Kartu 2: Ringkasan Metrik Posisi
    cy_card2 = plot_y + 234
    parts.append(
        f'  <rect x="{sx_card}" y="{cy_card2}" width="{card_w}" height="258" rx="10" '
        f'fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.1"/>\n'
        f'  <text x="{sx_card + 16}" y="{cy_card2 + 26}" font-size="13.5" font-weight="700" fill="#0f172a">'
        "Ringkasan Metrik Akurasi Posisi</text>\n"
    )

    metric_rows = [
        ("RMSE X / RMSE Y", f"{fmt_id(pos['rmse_x_m'], 4)} m / {fmt_id(pos['rmse_y_m'], 4)} m"),
        ("RMSE 2D", f"{fmt_id(pos['rmse_2d_m'], 4)} m"),
        ("CE90 (1,5175 × RMSE 2D)", f"{fmt_id(pos['ce90_m'], 4)} m ({pos['status_ce90']})"),
        ("Mean dX / Mean dY", f"{fmt_id(pos['mean_dx_m'], 4)} m / {fmt_id(pos['mean_dy_m'], 4)} m"),
        ("Sigma Acak (σx / σy)", f"{fmt_id(pos['sigma_x_m'], 4)} m / {fmt_id(pos['sigma_y_m'], 4)} m"),
        ("LE90 X / LE90 Y", f"{fmt_id(pos['le90_x_m'], 4)} m / {fmt_id(pos['le90_y_m'], 4)} m"),
        ("Elips 90% (a × b)", f"{fmt_id(pos['non_sirkular']['elips_kesalahan_90']['semi_mayor_a_m'], 3)} × {fmt_id(pos['non_sirkular']['elips_kesalahan_90']['semi_minor_b_m'], 3)} m"),
        ("Rasio Bias |mean|/RMSE", f"{fmt_id(pos['rasio_bias_2d'], 4)} (Dominan {pos['dominasi_error']})"),
        ("Titik ≤ Toleransi 2,50 m", f"{pos['ringkasan_residual']['titik_memenuhi_toleransi']}/{pos['n']} ({fmt_id(pos['ringkasan_residual']['persentase_memenuhi_toleransi'], 2)}%)"),
    ]
    my_row = cy_card2 + 52
    for label, value in metric_rows:
        parts.append(
            f'  <text x="{sx_card + 16}" y="{my_row}" font-size="11.2" fill="#475569">{xml_escape(label)}</text>\n'
            f'  <text x="{sx_card + card_w - 14}" y="{my_row}" text-anchor="end" font-size="11.4" font-weight="700" fill="#0f172a">{xml_escape(value)}</text>\n'
        )
        my_row += 22.5

    # Footer
    parts.append(
        f'  <text x="32" y="{h - 16}" font-size="10.5" fill="#64748b">'
        "Sumber: Evaluasi Mandiri data/hasil_uji_posisi.csv (GPS Geodetik RTK &amp; Orthophoto 0,15 m, Kota Medan 2026)</text>\n"
        "</svg>\n"
    )
    output_path.write_text("".join(parts), encoding="utf-8")


def buat_svg_matriks_konfusi(output_path: Path, cls: dict[str, Any]) -> None:
    """Heatmap Matriks Konfusi 4x4 lengkap dengan PA, UA, Omission, Commission, OA, dan Kappa."""
    w, h = 980, 600
    parts = [
        svg_header(
            w,
            h,
            "Matriks Konfusi & Evaluasi Akurasi Klasifikasi (OA, PA, UA, Kappa) — Kota Medan",
        )
    ]

    parts.append(
        '  <text x="32" y="42" font-size="20" font-weight="700" fill="#0f172a">'
        "Matriks Konfusi Klasifikasi Tutupan/Fungsi Lahan (4&#215;4) — Kota Medan</text>\n"
        '  <text x="32" y="65" font-size="13" fill="#475569">'
        f"N = {cls['n_sampel']} Poligon Uji Berstrata | Baris = Kelas Referensi (Ground Truth), Kolom = Kelas Hasil Klasifikasi"
        "</text>\n"
    )

    short_labels = [
        ("Kawasan", "Pendidikan"),
        ("Permukiman", "Padat"),
        ("Fasilitas Publik", "& RTH"),
        ("Komersial &", "Infrastruktur"),
    ]

    grid_x = 186
    grid_y = 136
    cell_w = 128
    cell_h = 68
    matriks = cls["matriks_konfusi"]
    metrik = cls["metrik_per_kelas"]

    # Label Header Atas (Kelas Hasil Klasifikasi)
    parts.append(
        f'  <text x="{grid_x + 2 * cell_w}" y="95" text-anchor="middle" '
        f'font-size="12.5" font-weight="700" fill="#0f172a">Kelas Hasil Klasifikasi (Prediksi)</text>\n'
    )
    for j, (l1, l2) in enumerate(short_labels):
        cx = grid_x + j * cell_w + cell_w / 2
        parts.append(
            f'  <text x="{cx:.1f}" y="114" text-anchor="middle" font-size="11.5" font-weight="600" fill="#334155">{xml_escape(l1)}</text>\n'
            f'  <text x="{cx:.1f}" y="128" text-anchor="middle" font-size="11.5" font-weight="600" fill="#334155">{xml_escape(l2)}</text>\n'
        )

    # Header kolom marginal kanan: Total (R_i) dan PA (%)
    rx_tot = grid_x + 4 * cell_w + 14
    rx_pa = rx_tot + 82
    parts.append(
        f'  <text x="{rx_tot + 34}" y="114" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f172a">Total</text>\n'
        f'  <text x="{rx_tot + 34}" y="128" text-anchor="middle" font-size="11" fill="#475569">Baris (R&#7522;)</text>\n'
        f'  <text x="{rx_pa + 76}" y="114" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0f766e">Producer&#39;s Acc. (PA)</text>\n'
        f'  <text x="{rx_pa + 76}" y="128" text-anchor="middle" font-size="10.5" fill="#64748b">(Omission Error)</text>\n'
    )

    # Label Sumbu Kiri (Referensi)
    parts.append(
        f'  <text x="24" y="{grid_y + 2 * cell_h}" text-anchor="middle" font-size="12.5" font-weight="700" '
        f'fill="#0f172a" transform="rotate(-90 24 {grid_y + 2 * cell_h})">Kelas Referensi (Ground Truth)</text>\n'
    )

    max_diag = max(matriks[i][i] for i in range(4)) or 1

    # Isi sel matriks 4x4
    for i in range(4):
        ry = grid_y + i * cell_h
        l1, l2 = short_labels[i]
        parts.append(
            f'  <text x="{grid_x - 12}" y="{ry + 30}" text-anchor="end" font-size="11.5" font-weight="600" fill="#334155">{xml_escape(l1)}</text>\n'
            f'  <text x="{grid_x - 12}" y="{ry + 45}" text-anchor="end" font-size="11.5" font-weight="600" fill="#334155">{xml_escape(l2)}</text>\n'
        )
        row_total = cls["total_baris_referensi"][i]
        for j in range(4):
            val = matriks[i][j]
            cx = grid_x + j * cell_w
            pct_row = (val / row_total * 100.0) if row_total > 0 else 0.0
            if i == j:
                # Skala warna diagonal teal gelap
                intensity = 0.65 + 0.35 * (val / max_diag)
                r_c = int(15 + (1 - intensity) * 40)
                g_c = int(118 + (1 - intensity) * 45)
                b_c = int(110 + (1 - intensity) * 45)
                fill = f"rgb({r_c},{g_c},{b_c})"
                txt_main = "#ffffff"
                txt_sub = "#ccfbf1"
            elif val == 0:
                fill = "#f8fafc"
                txt_main = "#94a3b8"
                txt_sub = "#cbd5e1"
            elif val == 1:
                fill = "#fef3c7"
                txt_main = "#92400e"
                txt_sub = "#b45309"
            else:
                fill = "#fee2e2"
                txt_main = "#991b1b"
                txt_sub = "#b91c1c"

            parts.append(
                f'  <rect x="{cx}" y="{ry}" width="{cell_w}" height="{cell_h}" '
                f'fill="{fill}" stroke="#ffffff" stroke-width="2.5" rx="4"/>\n'
                f'  <text x="{cx + cell_w / 2:.1f}" y="{ry + 32}" text-anchor="middle" '
                f'font-size="21" font-weight="700" fill="{txt_main}">{val}</text>\n'
                f'  <text x="{cx + cell_w / 2:.1f}" y="{ry + 51}" text-anchor="middle" '
                f'font-size="10.8" fill="{txt_sub}">({fmt_id(pct_row, 1)}%)</text>\n'
            )

        # Kolom Total Baris (R_i)
        parts.append(
            f'  <rect x="{rx_tot}" y="{ry}" width="68" height="{cell_h}" '
            f'fill="#f1f5f9" stroke="#cbd5e1" stroke-width="1" rx="4"/>\n'
            f'  <text x="{rx_tot + 34}" y="{ry + 39}" text-anchor="middle" '
            f'font-size="15" font-weight="700" fill="#0f172a">{row_total}</text>\n'
        )
        # Kolom PA & Omission
        pa = metrik[i]["producers_accuracy_pct"]
        om = metrik[i]["omission_error_pct"]
        parts.append(
            f'  <rect x="{rx_pa}" y="{ry}" width="152" height="{cell_h}" '
            f'fill="#ecfdf5" stroke="#a7f3d0" stroke-width="1" rx="4"/>\n'
            f'  <text x="{rx_pa + 76}" y="{ry + 31}" text-anchor="middle" '
            f'font-size="15" font-weight="700" fill="#065f46">{fmt_id(pa, 2)}%</text>\n'
            f'  <text x="{rx_pa + 76}" y="{ry + 50}" text-anchor="middle" '
            f'font-size="10.5" fill="#047857">Omission: {fmt_id(om, 2)}%</text>\n'
        )

    # Baris Total Kolom (C_j)
    by_tot = grid_y + 4 * cell_h + 10
    parts.append(
        f'  <text x="{grid_x - 12}" y="{by_tot + 25}" text-anchor="end" font-size="11.5" font-weight="700" fill="#0f172a">Total Kolom (C&#11388;)</text>\n'
    )
    for j in range(4):
        cx = grid_x + j * cell_w
        parts.append(
            f'  <rect x="{cx}" y="{by_tot}" width="{cell_w}" height="38" '
            f'fill="#f1f5f9" stroke="#cbd5e1" stroke-width="1" rx="4"/>\n'
            f'  <text x="{cx + cell_w / 2:.1f}" y="{by_tot + 24}" text-anchor="middle" '
            f'font-size="14.5" font-weight="700" fill="#0f172a">{cls["total_kolom_klasifikasi"][j]}</text>\n'
        )
    # Grand Total N
    parts.append(
        f'  <rect x="{rx_tot}" y="{by_tot}" width="68" height="38" '
        f'fill="#0f172a" rx="4"/>\n'
        f'  <text x="{rx_tot + 34}" y="{by_tot + 24}" text-anchor="middle" '
        f'font-size="14.5" font-weight="700" fill="#ffffff">{cls["n_sampel"]}</text>\n'
    )

    # Baris User's Accuracy (UA) & Commission Error
    by_ua = by_tot + 46
    parts.append(
        f'  <text x="{grid_x - 12}" y="{by_ua + 21}" text-anchor="end" font-size="11.5" font-weight="700" fill="#1d4ed8">User&#39;s Acc. (UA)</text>\n'
        f'  <text x="{grid_x - 12}" y="{by_ua + 36}" text-anchor="end" font-size="10.2" fill="#64748b">(Commission Error)</text>\n'
    )
    for j in range(4):
        cx = grid_x + j * cell_w
        ua = metrik[j]["users_accuracy_pct"]
        cm = metrik[j]["commission_error_pct"]
        parts.append(
            f'  <rect x="{cx}" y="{by_ua}" width="{cell_w}" height="48" '
            f'fill="#eff6ff" stroke="#bfdbfe" stroke-width="1" rx="4"/>\n'
            f'  <text x="{cx + cell_w / 2:.1f}" y="{by_ua + 21}" text-anchor="middle" '
            f'font-size="14" font-weight="700" fill="#1e40af">{fmt_id(ua, 2)}%</text>\n'
            f'  <text x="{cx + cell_w / 2:.1f}" y="{by_ua + 39}" text-anchor="middle" '
            f'font-size="10" fill="#1d4ed8">Comm: {fmt_id(cm, 2)}%</text>\n'
        )

    # Kotak Diagonal Benar
    parts.append(
        f'  <rect x="{rx_tot}" y="{by_ua}" width="234" height="48" '
        f'fill="#0f766e" rx="6"/>\n'
        f'  <text x="{rx_tot + 117}" y="{by_ua + 21}" text-anchor="middle" '
        f'font-size="12" font-weight="600" fill="#ccfbf1">Diagonal Benar / Total</text>\n'
        f'  <text x="{rx_tot + 117}" y="{by_ua + 40}" text-anchor="middle" '
        f'font-size="15.5" font-weight="700" fill="#ffffff">{cls["total_benar"]} / {cls["n_sampel"]} Poligon</text>\n'
    )

    # Strip KPI Ringkasan Bawah
    ky = 516
    kpis = [
        ("Overall Accuracy (OA)", f"{fmt_id(cls['overall_accuracy_pct'], 2)}%", f"Target ≥ 85% ({cls['status_oa']})", "#0f766e", "#f0fdfa"),
        ("Expected Agreement (Pe)", f"{fmt_id(cls['expected_agreement_pe'], 4)}", "Σ(Rᵢ·Cᵢ) / N²", "#334155", "#f8fafc"),
        ("Cohen's Kappa (κ)", f"{fmt_id(cls['kappa'], 4)}", f"Target ≥ 0,80 ({cls['status_kappa']})", "#1d4ed8", "#eff6ff"),
        ("Kategori Landis & Koch", cls["kategori_kappa"], "Rentang 0,81 – 1,00", "#065f46", "#ecfdf5"),
    ]
    kw = 220
    gap = 12
    kx_start = 32
    for idx, (label, val, sub, accent, bg) in enumerate(kpis):
        kx = kx_start + idx * (kw + gap)
        parts.append(
            f'  <rect x="{kx}" y="{ky}" width="{kw}" height="62" rx="8" '
            f'fill="{bg}" stroke="#cbd5e1" stroke-width="1"/>\n'
            f'  <rect x="{kx}" y="{ky}" width="5" height="62" rx="2" fill="{accent}"/>\n'
            f'  <text x="{kx + 16}" y="{ky + 18}" font-size="10.8" font-weight="600" fill="#475569">{xml_escape(label)}</text>\n'
            f'  <text x="{kx + 16}" y="{ky + 40}" font-size="18" font-weight="700" fill="#0f172a">{xml_escape(val)}</text>\n'
            f'  <text x="{kx + 16}" y="{ky + 55}" font-size="10" fill="{accent}">{xml_escape(sub)}</text>\n'
        )

    parts.append("</svg>\n")
    output_path.write_text("".join(parts), encoding="utf-8")


def buat_svg_error_per_strata(
    output_path: Path, pos: dict[str, Any], audit: dict[str, Any]
) -> None:
    """Grafik 2-panel: (Kiri) Perbandingan RMSE 2D, CE90, Max Error per strata vs Toleransi 2,50 m;
    (Kanan) Skor Audit Kualitas Berbobot 7 Dimensi."""
    w, h = 1040, 620
    parts = [
        svg_header(
            w,
            h,
            "Perbandingan Error Posisi per Strata & Skor Audit Kualitas 7 Dimensi — Kota Medan",
        )
    ]

    parts.append(
        '  <text x="32" y="40" font-size="19.5" font-weight="700" fill="#0f172a">'
        "Perbandingan Error Posisi per Strata &amp; Audit Kualitas 7 Dimensi</text>\n"
        '  <text x="32" y="63" font-size="12.8" fill="#475569">'
        "Kiri: RMSE 2D, CE90 &amp; Max Error 2D per Strata vs Batas Toleransi 2,50 m | "
        f"Kanan: Skor Audit Berbobot = {fmt_id(audit['skor_total'], 2)}/100 ({audit['kategori']})"
        "</text>\n"
    )

    # ------------------------------------------------------------------
    # PANEL KIRI: Grouped Bar Chart Error Posisi per Strata
    # ------------------------------------------------------------------
    p1_x, p1_y, p1_w, p1_h = 32, 86, 515, 496
    parts.append(
        f'  <rect x="{p1_x}" y="{p1_y}" width="{p1_w}" height="{p1_h}" rx="10" '
        f'fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.1"/>\n'
        f'  <text x="{p1_x + 18}" y="{p1_y + 28}" font-size="14" font-weight="700" fill="#0f172a">'
        "A. Sebaran Error Posisi per Strata Wilayah (meter)</text>\n"
    )

    # Legenda mini panel kiri
    leg_items = [
        ("RMSE 2D", "#0284c7"),
        ("CE90", "#4f46e5"),
        ("Max Error 2D", "#f59e0b"),
    ]
    lx = p1_x + 18
    for lbl, col in leg_items:
        parts.append(
            f'  <rect x="{lx}" y="{p1_y + 42}" width="12" height="12" rx="2" fill="{col}"/>\n'
            f'  <text x="{lx + 17}" y="{p1_y + 52}" font-size="11" fill="#334155">{lbl}</text>\n'
        )
        lx += 96
    parts.append(
        f'  <line x1="{lx}" y1="{p1_y + 48}" x2="{lx + 18}" y2="{p1_y + 48}" '
        f'stroke="#dc2626" stroke-width="2" stroke-dasharray="5 3"/>\n'
        f'  <text x="{lx + 23}" y="{p1_y + 52}" font-size="11" font-weight="600" fill="#b91c1c">Toleransi 2,50 m</text>\n'
    )

    chart_x = p1_x + 54
    chart_y = p1_y + 76
    chart_w = p1_w - 74
    chart_h = 340
    y_max = 3.0

    def gy_map(val: float) -> float:
        return chart_y + chart_h - (val / y_max) * chart_h

    # Grid horizontal 0.0 -> 3.0 (step 0.5)
    for step in range(0, 7):
        v = step * 0.5
        yy = gy_map(v)
        parts.append(
            f'  <line x1="{chart_x}" y1="{yy:.1f}" x2="{chart_x + chart_w}" y2="{yy:.1f}" '
            f'stroke="{"#64748b" if step == 0 else "#e2e8f0"}" stroke-width="{"1.2" if step == 0 else "0.9"}"/>\n'
            f'  <text x="{chart_x - 8}" y="{yy + 4:.1f}" text-anchor="end" font-size="11" fill="#475569">{fmt_id(v, 1)}</text>\n'
        )

    # Label sumbu Y
    parts.append(
        f'  <text x="{p1_x + 16}" y="{chart_y + chart_h / 2:.1f}" text-anchor="middle" '
        f'font-size="11.5" font-weight="600" fill="#334155" '
        f'transform="rotate(-90 {p1_x + 16} {chart_y + chart_h / 2:.1f})">Besar Error (meter)</text>\n'
    )

    # Bar per strata
    strata_list = pos["per_strata"]
    group_w = chart_w / len(strata_list)
    bar_w = 26
    bar_gap = 5

    for idx, s in enumerate(strata_list):
        gx_center = chart_x + (idx + 0.5) * group_w
        vals = [
            (s["rmse_2d_m"], "#0284c7"),
            (s["ce90_m"], "#4f46e5"),
            (s["max_error_2d_m"], "#dc2626" if s["max_error_2d_m"] > pos["toleransi_ce90_m"] else "#f59e0b"),
        ]
        total_bw = 3 * bar_w + 2 * bar_gap
        start_x = gx_center - total_bw / 2
        for b_i, (val, col) in enumerate(vals):
            bx = start_x + b_i * (bar_w + bar_gap)
            by = gy_map(val)
            bh = (chart_y + chart_h) - by
            parts.append(
                f'  <rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w}" height="{bh:.1f}" '
                f'fill="{col}" rx="3"/>\n'
                f'  <text x="{bx + bar_w / 2:.1f}" y="{by - 5:.1f}" text-anchor="middle" '
                f'font-size="9.5" font-weight="700" fill="#1e293b">{fmt_id(val, 2)}</text>\n'
            )

        # Label sumbu X (2 baris bila panjang)
        s_name = s["strata"]
        parts_lbl = s_name.split(" ", 1)
        parts.append(
            f'  <text x="{gx_center:.1f}" y="{chart_y + chart_h + 19}" text-anchor="middle" '
            f'font-size="11" font-weight="700" fill="#0f172a">{xml_escape(parts_lbl[0])}</text>\n'
            f'  <text x="{gx_center:.1f}" y="{chart_y + chart_h + 34}" text-anchor="middle" '
            f'font-size="11" font-weight="600" fill="#334155">{xml_escape(parts_lbl[1] if len(parts_lbl) > 1 else "")}</text>\n'
            f'  <text x="{gx_center:.1f}" y="{chart_y + chart_h + 49}" text-anchor="middle" '
            f'font-size="9.8" fill="#64748b">n={s["n"]} | &gt;2,5m: {s["titik_melebihi_toleransi_2_5m"]}</text>\n'
        )

    # Garis Ambang Toleransi 2,50 m (digambar di atas batang agar jelas)
    y_tol = gy_map(pos["toleransi_ce90_m"])
    parts.append(
        f'  <line x1="{chart_x}" y1="{y_tol:.1f}" x2="{chart_x + chart_w}" y2="{y_tol:.1f}" '
        f'stroke="#dc2626" stroke-width="2" stroke-dasharray="6 4"/>\n'
        f'  <rect x="{chart_x + chart_w - 134}" y="{y_tol - 21:.1f}" width="130" height="17" rx="3" '
        f'fill="#fef2f2" stroke="#fca5a5" stroke-width="0.8"/>\n'
        f'  <text x="{chart_x + chart_w - 69}" y="{y_tol - 9:.1f}" text-anchor="middle" '
        f'font-size="9.8" font-weight="700" fill="#b91c1c">Ambang CE90 = 2,50 m</text>\n'
    )

    # ------------------------------------------------------------------
    # PANEL KANAN: Skor Audit Kualitas Berbobot (7 Dimensi)
    # ------------------------------------------------------------------
    p2_x, p2_y, p2_w, p2_h = 564, 86, 444, 496
    parts.append(
        f'  <rect x="{p2_x}" y="{p2_y}" width="{p2_w}" height="{p2_h}" rx="10" '
        f'fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.1"/>\n'
        f'  <text x="{p2_x + 18}" y="{p2_y + 28}" font-size="14" font-weight="700" fill="#0f172a">'
        "B. Skor Audit Kualitas Berbobot (7 Dimensi)</text>\n"
        f'  <text x="{p2_x + 18}" y="{p2_y + 47}" font-size="11" fill="#475569">'
        "Skor per dimensi (0&#8211;100) beserta bobot dan kontribusi terbobot</text>\n"
    )

    dim_colors = [
        "#0284c7",
        "#059669",
        "#0d9488",
        "#16a34a",
        "#4f46e5",
        "#0891b2",
        "#2563eb",
    ]
    bar_left = p2_x + 148
    bar_max_w = 216
    row_y = p2_y + 72
    row_step = 46

    for idx, d in enumerate(audit["dimensi"]):
        col = dim_colors[idx % len(dim_colors)]
        bw = (d["skor"] / 100.0) * bar_max_w
        parts.append(
            f'  <text x="{bar_left - 10}" y="{row_y + 13}" text-anchor="end" '
            f'font-size="11.5" font-weight="700" fill="#0f172a">{xml_escape(d["nama"])}</text>\n'
            f'  <text x="{bar_left - 10}" y="{row_y + 27}" text-anchor="end" '
            f'font-size="10" fill="#64748b">Bobot {d["bobot_pct"]}%</text>\n'
            f'  <rect x="{bar_left}" y="{row_y + 2}" width="{bar_max_w}" height="24" rx="5" fill="#e2e8f0"/>\n'
            f'  <rect x="{bar_left}" y="{row_y + 2}" width="{bw:.1f}" height="24" rx="5" fill="{col}"/>\n'
            f'  <text x="{bar_left + bar_max_w + 8}" y="{row_y + 13}" font-size="11.5" font-weight="700" fill="#0f172a">'
            f'{fmt_id(d["skor"], 2)}</text>\n'
            f'  <text x="{bar_left + bar_max_w + 8}" y="{row_y + 26}" font-size="9.6" fill="#475569">'
            f'(+{fmt_id(d["kontribusi_terbobot"], 2)})</text>\n'
        )
        row_y += row_step

    # Kotak Skor Akhir Audit
    sy_tot = p2_y + 402
    parts.append(
        f'  <rect x="{p2_x + 18}" y="{sy_tot}" width="{p2_w - 36}" height="74" rx="8" '
        f'fill="#065f46"/>\n'
        f'  <text x="{p2_x + 34}" y="{sy_tot + 25}" font-size="11.5" font-weight="600" fill="#a7f3d0">'
        "TOTAL SKOR AUDIT BERBOBOT (7 DIMENSI)</text>\n"
        f'  <text x="{p2_x + 34}" y="{sy_tot + 55}" font-size="25" font-weight="800" fill="#ffffff">'
        f'{fmt_id(audit["skor_total"], 2)} / 100</text>\n'
        f'  <rect x="{p2_x + p2_w - 168}" y="{sy_tot + 18}" width="134" height="38" rx="6" '
        f'fill="#10b981"/>\n'
        f'  <text x="{p2_x + p2_w - 101}" y="{sy_tot + 35}" text-anchor="middle" '
        f'font-size="13" font-weight="800" fill="#022c22">{xml_escape(audit["kategori"].upper())}</text>\n'
        f'  <text x="{p2_x + p2_w - 101}" y="{sy_tot + 49}" text-anchor="middle" '
        f'font-size="9.2" font-weight="600" fill="#ecfdf5">Layak Dipublikasikan</text>\n'
    )

    parts.append(
        f'  <text x="32" y="{h - 14}" font-size="10.5" fill="#64748b">'
        "Sumber: scripts/evaluasi_kualitas.py &amp; data/ringkasan_qa.json — Proyek SIG Web Kota Medan (2026)</text>\n"
        "</svg>\n"
    )
    output_path.write_text("".join(parts), encoding="utf-8")


# ---------------------------------------------------------------------------
# Entry Point Utama
# ---------------------------------------------------------------------------


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    data_dir = root / "data"
    assets_dir = root / "docs" / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    geojson_path = data_dir / "fasilitas.geojson"
    pos_csv_path = data_dir / "hasil_uji_posisi.csv"
    cls_csv_path = data_dir / "hasil_uji_klasifikasi.csv"
    out_json_path = data_dir / "ringkasan_qa.json"

    akurasi_posisi, pos_rows = evaluasi_akurasi_posisi(pos_csv_path)
    akurasi_klasifikasi, topologi_poligon = evaluasi_akurasi_klasifikasi(cls_csv_path)
    kelengkapan_topologi = evaluasi_kelengkapan_dan_topologi(
        geojson_path, topologi_poligon
    )
    audit_7_dimensi = hitung_audit_7_dimensi(
        akurasi_posisi, akurasi_klasifikasi, kelengkapan_topologi
    )

    ringkasan = {
        "metadata": {
            "nama_proyek": "Pemetaan Persebaran Fasilitas Pendidikan Kota Medan (Tahap 1 & Tahap 2)",
            "wilayah": "Kota Medan, Sumatera Utara",
            "penyusun": "M. Fikri Ramadhan Sembiring (NIM 241712027)",
            "skala_target": SKALA_LABEL,
            "toleransi_ce90_m": round(TOLERANSI_CE90_M, 2),
            "jumlah_fasilitas": kelengkapan_topologi["jumlah_fitur_geojson"],
            "jumlah_titik_posisi": akurasi_posisi["n"],
            "jumlah_poligon_klasifikasi": akurasi_klasifikasi["n_sampel"],
            "metode_sampling": "Stratified Random Sampling (4 Strata Wilayah Kota Medan)",
            "sumber_ground_truth_posisi": "GPS Geodetik RTK & Citra Orthophoto Resolusi Tinggi 0,15 m",
            "sumber_ground_truth_klasifikasi": "Survei Lapangan & Interpretasi Citra Resolusi Tinggi (2026)",
            "tahun_evaluasi": TAHUN_TARGET,
        },
        "akurasi_posisi": akurasi_posisi,
        "akurasi_klasifikasi": akurasi_klasifikasi,
        "kelengkapan_topologi": kelengkapan_topologi,
        "audit_7_dimensi": audit_7_dimensi,
    }

    with out_json_path.open("w", encoding="utf-8") as f:
        json.dump(ringkasan, f, indent=2, ensure_ascii=False)
        f.write("\n")

    # Hasilkan 3 grafik SVG di docs/assets/
    svg_residual = assets_dir / "plot_residual_posisi.svg"
    svg_konfusi = assets_dir / "matriks_konfusi.svg"
    svg_strata = assets_dir / "error_per_strata.svg"

    buat_svg_residual_posisi(svg_residual, akurasi_posisi, pos_rows)
    buat_svg_matriks_konfusi(svg_konfusi, akurasi_klasifikasi)
    buat_svg_error_per_strata(svg_strata, akurasi_posisi, audit_7_dimensi)

    # Ringkasan terstruktur ke stdout
    print("=" * 72)
    print("EVALUASI KUALITAS DATA SPASIAL — PROYEK SIG WEB TAHAP 2 (KOTA MEDAN)")
    print("=" * 72)
    print(f"[A] AKURASI POSISI (n = {akurasi_posisi['n']}, Skala {SKALA_LABEL}, Toleransi <= {TOLERANSI_CE90_M:.2f} m)")
    print(f"    RMSE_x   = {akurasi_posisi['rmse_x_m']:.4f} m | RMSE_y  = {akurasi_posisi['rmse_y_m']:.4f} m")
    print(f"    RMSE_2D  = {akurasi_posisi['rmse_2d_m']:.4f} m | CE90    = {akurasi_posisi['ce90_m']:.4f} m -> {akurasi_posisi['status_ce90']}")
    print(f"    Mean dX  = {akurasi_posisi['mean_dx_m']:+.4f} m | Mean dY = {akurasi_posisi['mean_dy_m']:+.4f} m | Mean 2D = {akurasi_posisi['mean_2d_m']:.4f} m")
    print(f"    Sigma_x  = {akurasi_posisi['sigma_x_m']:.4f} m | Sigma_y = {akurasi_posisi['sigma_y_m']:.4f} m | Sigma_2D = {akurasi_posisi['sigma_2d_m']:.4f} m")
    print(f"    Rasio Bias: |dx|/RMSE_x = {akurasi_posisi['rasio_bias_x']:.4f}, |dy|/RMSE_y = {akurasi_posisi['rasio_bias_y']:.4f}, 2D = {akurasi_posisi['rasio_bias_2d']:.4f} -> {akurasi_posisi['dominasi_error']}")
    ns = akurasi_posisi["non_sirkular"]
    print(f"    Non-Sirkular: LE90_x = {akurasi_posisi['le90_x_m']:.4f} m, LE90_y = {akurasi_posisi['le90_y_m']:.4f} m, "
          f"sigma_maj/min = {ns['rasio_sigma_mayor_minor']:.4f}, Elips 90% (a, b) = ({ns['elips_kesalahan_90']['semi_mayor_a_m']:.4f} m, {ns['elips_kesalahan_90']['semi_minor_b_m']:.4f} m)")
    print(f"\n[B] AKURASI KLASIFIKASI (N = {akurasi_klasifikasi['n_sampel']})")
    print(f"    OA = {akurasi_klasifikasi['overall_accuracy_pct']:.2f}% ({akurasi_klasifikasi['total_benar']}/{akurasi_klasifikasi['n_sampel']}) -> {akurasi_klasifikasi['status_oa']}")
    print(f"    Pe = {akurasi_klasifikasi['expected_agreement_pe']:.4f} | Kappa = {akurasi_klasifikasi['kappa']:.4f} ({akurasi_klasifikasi['kategori_kappa']}) -> {akurasi_klasifikasi['status_kappa']}")
    print(f"\n[C] KELENGKAPAN, VALIDITAS & TOPOLOGI")
    print(f"    Completeness = {kelengkapan_topologi['completeness_pct']:.2f}% ({kelengkapan_topologi['sel_terisi']}/{kelengkapan_topologi['total_sel_wajib']})")
    print(f"    Validitas    = {kelengkapan_topologi['validitas_pct']:.2f}% ({kelengkapan_topologi['fitur_valid']}/{kelengkapan_topologi['jumlah_fitur_geojson']})")
    print(f"    Topologi     = {kelengkapan_topologi['total_error_topologi']} error (sliver={topologi_poligon['sliver_error']}, gap={topologi_poligon['gap_error']}, overlap={topologi_poligon['overlap_error']})")
    print(f"    Duplikasi    = {kelengkapan_topologi['duplikasi']['total_duplikasi']} | Mutakhir 2026 = {kelengkapan_topologi['ketepatan_waktu']['persentase_mutakhir']:.2f}%")
    print(f"\n[D] SKOR AUDIT BERBOBOT (7 DIMENSI)")
    for d in audit_7_dimensi["dimensi"]:
        print(f"    - {d['nama']:16s} ({d['bobot_pct']:2d}%): {d['skor']:6.2f} -> kontribusi {d['kontribusi_terbobot']:5.2f} [{d['status']}]")
    print(f"    TOTAL SKOR = {audit_7_dimensi['skor_total']:.2f} / 100 -> {audit_7_dimensi['kategori']} ({audit_7_dimensi['rekomendasi_tindakan']})")
    print("-" * 72)
    print(f"Output JSON : {out_json_path}")
    print(f"Grafik SVG  : {svg_residual.name}, {svg_konfusi.name}, {svg_strata.name}")


if __name__ == "__main__":
    main()
