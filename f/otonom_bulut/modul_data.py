"""data kategorisi — Veri işleme (12 görev).

Kaynak: saydamonur2002-tech/business-otomasion-deterministik-pack
        catalogs/cloud-automation-triplets.json (2026-12-29, catalog_only)

Yürütücü bağlaması olan görevler — repo cloud_automation pilotlarıyla aynı çevrimdışı
referans mantığı (ağ yok, kimlik bilgisi yok, bulut yazması yok):
  data.05 — referans anlık görüntüsünü sıkı kurallarla doğrular
  data.12 — doğrulanmış referanstan deterministik referans raporu üretir

Kalan 10 görev BLOCKED_NO_EXECUTOR, tanınmayan kimlik UNKNOWN_TASK döner.
Eksik ya da tutarsız girdi kesin sonuç gibi sunulmaz: ERROR + gerekçe döner.
"""
import json
from decimal import Decimal, localcontext, ROUND_HALF_EVEN

DOMAIN = "data"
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
    "data.01": ("Veri toplama", "CLOUD-G22"),
    "data.02": ("Veri ayrıştırma", "CLOUD-G22"),
    "data.03": ("Veri temizleme", "CLOUD-G23"),
    "data.04": ("Veri dönüştürme", "CLOUD-G23"),
    "data.05": ("Veri doğrulama", "CLOUD-G24"),
    "data.06": ("Veri filtreleme", "CLOUD-G24"),
    "data.07": ("Veri birleştirme", "CLOUD-G25"),
    "data.08": ("Veri sınıflandırma", "CLOUD-G24"),
    "data.09": ("Akış verisi işleme", "CLOUD-G25"),
    "data.10": ("Veri aktarımı", "CLOUD-G22"),
    "data.11": ("Veri biçimi dönüştürme", "CLOUD-G23"),
    "data.12": ("Rapor oluşturma", "CLOUD-G25"),
}


def _ratio(n, d, scale=4):
    """Yuvarlama ROUND_HALF_EVEN; bölen yoksa tanımsız (None) döner."""
    if not d:
        return None
    with localcontext() as ctx:
        ctx.prec = 50
        return format(
            (Decimal(n) / Decimal(d)).quantize(Decimal(10) ** -scale, rounding=ROUND_HALF_EVEN),
            "f",
        )


def _validate(reference):
    """cloud_automation/data_automation.py validate() portu — aynı sıkı kurallar."""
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


def _data_05(girdi):
    rows = _validate(girdi)
    return {
        "validated": True,
        "rows": len(rows),
        "load_points": [r["target_pct"] for r in rows],
        "server": girdi["server"]["model"],
        "benchmark": girdi["server"]["benchmark"],
    }


def _data_12(girdi):
    """Referans raporu: yalnızca doğrulanmış ölçüm noktalarından, enerji hesabı yapmaz."""
    rows = _validate(girdi)
    peak = rows[-1]
    return {
        "report_schema": "referans-rapor/1",
        "server": girdi["server"]["model"],
        "cpu": girdi["server"]["cpu"],
        "benchmark": girdi["server"]["benchmark"],
        "source": girdi["source"],
        "points": [
            {
                "target_pct": r["target_pct"],
                "actual_pct_tenths": r["actual_pct_tenths"],
                "ssj_ops_s": r["ssj_ops_s"],
                "power_w": r["power_w"],
                "percent_of_measured_max_throughput": _ratio(100 * r["ssj_ops_s"], peak["ssj_ops_s"]),
                "percent_of_measured_max_power": _ratio(100 * r["power_w"], peak["power_w"]),
            }
            for r in rows
        ],
        "note": "SPEC ssj_ops/s SPEC'in Java iş yüküdür; Skillpack, SQL ya da bulut API hacmi değildir.",
    }


BOUND = {"data.05": _data_05, "data.12": _data_12}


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
        except Exception as exc:  # fail-closed: kesin sonuç yerine gerekçeli hata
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
