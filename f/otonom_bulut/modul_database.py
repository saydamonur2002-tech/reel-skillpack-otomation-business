"""database kategorisi — Veritabanı (9 görev).

Kaynak: saydamonur2002-tech/business-otomasion-deterministik-pack
        catalogs/cloud-automation-triplets.json (2026-12-29, catalog_only)

Yürütücü bağlaması olan tek görev:
  database.03 — doğrulanmış referans satırlarını bellek içi SQLite tablosuna yazıp
                sıralı SELECT ile geri okur (cloud_automation/data_automation.py
                sql_rows() portu). Ağ, dosya, kimlik bilgisi ve kalıcı yazma yoktur.

Kalan 8 görev BLOCKED_NO_EXECUTOR, tanınmayan kimlik UNKNOWN_TASK döner.
"""
import json
import sqlite3
from contextlib import closing

DOMAIN = "database"
KAYNAK = "catalogs/cloud-automation-triplets.json"
INPUT_BYTE_LIMIT = 65536

FIELDS = ("target_pct", "actual_pct_tenths", "ssj_ops_s", "power_w")
REFERENCE_FIELDS = {
    "schema_version", "source", "test_date", "publication_date", "server", "measurements",
}
SERVER_FIELDS = {
    "model", "cpu", "nodes", "physical_cores", "hardware_threads", "memory_reported_gb",
    "disk_reported_gb", "network_reported_mbit_s", "os", "benchmark", "overall_ssj_ops_per_watt",
}

TASKS = {
    "database.01": ("Veritabanı oluşturma", "CLOUD-G07"),
    "database.02": ("Kayıt ekleme, okuma, güncelleme ve silme", "CLOUD-G08"),
    "database.03": ("Sorgu çalıştırma", "CLOUD-G08"),
    "database.04": ("İndeks oluşturma", "CLOUD-G08"),
    "database.05": ("Veri çoğaltma", "CLOUD-G09"),
    "database.06": ("Veri taşıma", "CLOUD-G07"),
    "database.07": ("Veritabanı yedekleme", "CLOUD-G09"),
    "database.08": ("Önbellek yönetimi", "CLOUD-G09"),
    "database.09": ("Şema yönetimi", "CLOUD-G07"),
}


def _validate(reference):
    """data_automation.py validate() portu — SQLite turundan önce aynı sıkı denetim."""
    if reference is None:
        raise ValueError("girdi (referans anlık görüntüsü) zorunlu")
    raw = json.dumps(reference, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(raw) > INPUT_BYTE_LIMIT:
        raise ValueError("input byte limit exceeded")
    if not isinstance(reference, dict) or set(reference) != REFERENCE_FIELDS:
        raise ValueError("reference schema")
    if reference.get("schema_version") != "1.0.0":
        raise ValueError("reference schema")
    server = reference["server"]
    if not isinstance(server, dict) or set(server) != SERVER_FIELDS:
        raise ValueError("server schema")
    for k in (
        "nodes", "physical_cores", "hardware_threads", "memory_reported_gb",
        "disk_reported_gb", "network_reported_mbit_s", "overall_ssj_ops_per_watt",
    ):
        if type(server[k]) is not int or server[k] <= 0:
            raise ValueError("invalid physical reference")
    if (
        server["nodes"] != 1
        or server["hardware_threads"] < server["physical_cores"]
        or server["benchmark"] != "SPECpower_ssj2008"
    ):
        raise ValueError("single node SPECpower reference required")
    if any(not isinstance(server[k], str) or not server[k] for k in ("model", "cpu", "os", "benchmark")):
        raise ValueError("invalid server label")
    if any(not isinstance(reference[k], str) or not reference[k] for k in ("source", "test_date", "publication_date")):
        raise ValueError("invalid source metadata")
    rows = reference["measurements"]
    if not isinstance(rows, list) or len(rows) != 11:
        raise ValueError("exactly eleven load points required")
    for r in rows:
        if not isinstance(r, dict) or set(r) != set(FIELDS):
            raise ValueError("bad measurement")
        if any(type(r[k]) is not int for k in FIELDS):
            raise ValueError("bad measurement")
        if not (
            0 <= r["target_pct"] <= 100
            and 0 <= r["actual_pct_tenths"] <= 1000
            and r["ssj_ops_s"] >= 0
            and r["power_w"] > 0
        ):
            raise ValueError("out-of-range measurement")
    rows = sorted(rows, key=lambda x: x["target_pct"])
    if [r["target_pct"] for r in rows] != list(range(0, 101, 10)):
        raise ValueError("missing or duplicate load points")
    if rows[0]["ssj_ops_s"] != 0 or rows[0]["actual_pct_tenths"] != 0:
        raise ValueError("missing or duplicate load points")
    if any(a["ssj_ops_s"] >= b["ssj_ops_s"] or a["power_w"] > b["power_w"] for a, b in zip(rows, rows[1:])):
        raise ValueError("reference curve order")
    ratio = sum(r["ssj_ops_s"] for r in rows) / sum(r["power_w"] for r in rows)
    if abs(ratio - server["overall_ssj_ops_per_watt"]) > server["overall_ssj_ops_per_watt"] * 0.005:
        raise ValueError("published aggregate inconsistent with displayed rows")
    return rows


def _database_03(girdi):
    """Bellek içi SQLite: CREATE TABLE -> executemany -> sıralı SELECT -> tur karşılaştırması."""
    rows = _validate(girdi)
    with closing(sqlite3.connect(":memory:")) as con:
        con.execute(
            "CREATE TABLE loads(target_pct INTEGER PRIMARY KEY, actual_pct_tenths INTEGER NOT NULL,"
            " ssj_ops_s INTEGER NOT NULL, power_w INTEGER NOT NULL)"
        )
        con.executemany(
            "INSERT INTO loads VALUES (?, ?, ?, ?)",
            [tuple(r[k] for k in FIELDS) for r in rows],
        )
        fetched = [
            dict(zip(FIELDS, r))
            for r in con.execute(
                "SELECT target_pct, actual_pct_tenths, ssj_ops_s, power_w FROM loads ORDER BY target_pct"
            )
        ]
    if fetched != rows:
        raise RuntimeError("SQLite round-trip mismatch")
    return {"rows": fetched, "count": len(fetched), "order_by": "target_pct"}


BOUND = {"database.03": _database_03}


def main(task_ids: list[str] = None, girdi: dict = None) -> dict:
    """Bu kategorideki istenen görevleri yürütür ya da fail-closed reddeder."""
    sonuc = []
    for tid in task_ids or []:
        if tid not in TASKS:
            sonuc.append({"task_id": tid, "status": "UNKNOWN_TASK", "domain": DOMAIN})
            continue
        baslik, grup = TASKS[tid]
        uygula = BOUND.get(tid)
        if uygula is None:
            sonuc.append({
                "task_id": tid, "title": baslik, "group": grup,
                "status": "BLOCKED_NO_EXECUTOR",
            })
            continue
        try:
            sonuc.append({
                "task_id": tid, "title": baslik, "group": grup,
                "status": "OK", "result": uygula(girdi),
            })
        except Exception as exc:
            sonuc.append({
                "task_id": tid, "title": baslik, "group": grup,
                "status": "ERROR", "error": "%s: %s" % (type(exc).__name__, exc),
            })

    return {
        "domain": DOMAIN,
        "source": KAYNAK,
        "bound": sorted(BOUND),
        "results": sonuc,
        "summary": {
            "ok": sum(1 for r in sonuc if r["status"] == "OK"),
            "blocked": sum(1 for r in sonuc if r["status"] == "BLOCKED_NO_EXECUTOR"),
            "unknown": sum(1 for r in sonuc if r["status"] == "UNKNOWN_TASK"),
            "error": sum(1 for r in sonuc if r["status"] == "ERROR"),
        },
    }
