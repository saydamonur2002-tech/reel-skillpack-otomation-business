"""economics kategorisi — Ekonomik kaynak yönetimi (8 görev).

Kaynak: saydamonur2002-tech/business-otomasion-deterministik-pack
        catalogs/cloud-automation-triplets.json (2026-12-29, catalog_only)

Yürütücü bağlaması olan tek görev:
  economics.03 — yayımlanmış referans satırlarından 60 saniyelik enerji hesabı
                 (cloud_automation/capacity.py reference_curve portu).
                 Bu DOĞRUDAN donanım örneklemesi değildir: yayımlanmış ortalama
                 watt değerinden varsayımsal bir dakikadır. Rölanti satırında
                 işlem başına enerji tanımsızdır (null).

Kalan 7 görev BLOCKED_NO_EXECUTOR, tanınmayan kimlik UNKNOWN_TASK döner.
"""
import json
from decimal import Decimal, localcontext, ROUND_HALF_EVEN

DOMAIN = "economics"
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
    "economics.01": ("Kaynak tüketimi ölçme", "CLOUD-G29"),
    "economics.02": ("İşlem maliyeti hesaplama", "CLOUD-G29"),
    "economics.03": ("Enerji tüketimi ölçme", "CLOUD-G29"),
    "economics.04": ("Kota yönetimi", "CLOUD-G30"),
    "economics.05": ("Bütçe denetimi", "CLOUD-G30"),
    "economics.06": ("Faturalandırma", "CLOUD-G30"),
    "economics.07": ("Kullanılmayan kaynakları tespit etme", "CLOUD-G36"),
    "economics.08": ("Kaynak kullanımını optimize etme", "CLOUD-G36"),
}


def _ratio(n, d, scale=9):
    """capacity.ratio_str() portu — ROUND_HALF_EVEN, bölen yoksa None."""
    if not d:
        return None
    with localcontext() as ctx:
        ctx.prec = 50
        return format(
            (Decimal(n) / Decimal(d)).quantize(Decimal(10) ** -scale, rounding=ROUND_HALF_EVEN),
            "f",
        )


def _validate(reference):
    """data_automation.py validate() portu."""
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


def _economics_03(girdi):
    """60 saniyelik referans enerji hesabı: yayımlanmış watt -> varsayımsal dakika."""
    rows = _validate(girdi)
    return {
        "reference_only": True,
        "note": "Yayımlanmış ortalama watt değerinden 60 saniyelik varsayım; ölçülen tüketim değildir.",
        "points": [
            {
                "target_pct": r["target_pct"],
                "power_w": r["power_w"],
                "joules_per_60s": r["power_w"] * 60,
                "joules_per_ssj_op": _ratio(r["power_w"], r["ssj_ops_s"], 9),
            }
            for r in rows
        ],
    }


BOUND = {"economics.03": _economics_03}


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
