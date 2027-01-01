"""ANTİ-JEPA aktif / pasif karşılaştırması — aynı girdi, iki mod.

Mevcut mimari, koordinatör ve ANTİ-JEPA mekanizması DEĞİŞTİRİLMEZ.
Yöntem hafızası kopyalanmaz: repodaki cloud_automation/verified_methods.json
dosyası çalışma anında okunur ve hedef kümesine göre eşleşen yöntem tanımı
(order / layers / bindings / dependencies) kullanılır.

İki mod, aynı girdiyle çalıştırılır:
  AKTİF  — yöntem hafızası açık: hedef için doğrulanmış yöntem bulunur, görevler
           yöntemin order sırasına göre bağlamalarıyla yürütülür, çıktılar bağımsız
           tam-sayı oracle ile karşılaştırılır.
  PASİF  — yöntem hafızası kapalı: doğrulanmış yöntem yok → bağımlılık sırası ve
           bağlama bilinmiyor → hiçbir görev yürütülmez (fail-closed, iptal).

Dürüstlük sınırı: bu bir bulut işlemi değildir. Canlı bulut API çağrısı yapılmaz,
donanım tüketimi ölçülmez, ödül/ceza verilmez ve repodaki sentetik maruziyet
üreteci (anti_jepa.synthetic) kullanılmaz: girdi, repodaki yayımlanmış SPECpower
anlık görüntüsüdür. Buradaki sayılar kod düzeyinde doğrulama sayılarıdır.
"""
import hashlib
import json
import sqlite3
import urllib.request
from contextlib import closing
from decimal import Decimal, localcontext, ROUND_HALF_EVEN

REPO = "saydamonur2002-tech/business-otomasion-deterministik-pack"
MEMORY_PATH = "cloud_automation/verified_methods.json"
INPUT_BYTE_LIMIT = 65536
FIELDS = ("target_pct", "actual_pct_tenths", "ssj_ops_s", "power_w")
REFERENCE_FIELDS = {
    "schema_version", "source", "test_date", "publication_date", "server", "measurements",
}
SERVER_FIELDS = {
    "model", "cpu", "nodes", "physical_cores", "hardware_threads", "memory_reported_gb",
    "disk_reported_gb", "network_reported_mbit_s", "os", "benchmark", "overall_ssj_ops_per_watt",
}

IPTAL_NEDENI = {
    "BLOCKED_NO_VERIFIED_METHOD": (
        "ANTİ-JEPA yöntem hafızası bu modda devre dışı: hedef için doğrulanmış yöntem "
        "tanımı yok, dolayısıyla bağımlılık sırası (order), katmanlar (layers) ve "
        "bağlamalar (bindings) bilinmiyor. Görev yürütülmedi; kesin sonuç üretilmedi."
    ),
    "YONTEM_BULUNAMADI": (
        "Hafıza açık olmasına rağmen bu hedef kümesi için doğrulanmış yöntem yok; "
        "çalışma anında yeni aday aranmaz (mekanizma dışı), görev yürütülmedi."
    ),
}


def _ratio_dec(n, d, digits):
    """Hedef modüllerin kullandığı Decimal/ROUND_HALF_EVEN yardımı."""
    if not d:
        return None
    with localcontext() as ctx:
        ctx.prec = 50
        return format(
            (Decimal(n) / Decimal(d)).quantize(Decimal(10) ** -digits, rounding=ROUND_HALF_EVEN),
            "f",
        )


def _ratio_oracle(n, d, digits):
    """Bağımsız tam-sayı half-even oracle (anti_jepa.ratio ile aynı kural)."""
    if d == 0:
        return None
    q, r = divmod(n * 10 ** digits, d)
    q += int(2 * r > d or (2 * r == d and q % 2))
    whole, fraction = divmod(q, 10 ** digits)
    return "%d.%0*d" % (whole, digits, fraction)


def _validate(reference):
    """data_automation.validate() portu."""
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


def _validate_reference(reference):
    return {"rows": _validate(reference)}


def _query_reference_sqlite(reference):
    rows = _validate(reference)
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
    return {"rows": fetched}


def _render_reference_report(reference):
    rows = _validate(reference)
    peak = rows[-1]
    return {
        "points": [
            {
                "target_pct": r["target_pct"],
                "ssj_ops_s": r["ssj_ops_s"],
                "power_w": r["power_w"],
                "percent_of_measured_max_throughput": _ratio_dec(100 * r["ssj_ops_s"], peak["ssj_ops_s"], 4),
                "percent_of_measured_max_power": _ratio_dec(100 * r["power_w"], peak["power_w"], 4),
            }
            for r in rows
        ]
    }


def _reference_energy_calculation(reference):
    rows = _validate(reference)
    return {
        "points": [
            {
                "target_pct": r["target_pct"],
                "power_w": r["power_w"],
                "joules_per_60s": r["power_w"] * 60,
                "joules_per_ssj_op": _ratio_dec(r["power_w"], r["ssj_ops_s"], 9),
            }
            for r in rows
        ]
    }


BINDINGS = {
    "validate_reference": _validate_reference,
    "query_reference_sqlite": _query_reference_sqlite,
    "render_reference_report": _render_reference_report,
    "reference_energy_calculation": _reference_energy_calculation,
}


def _oracle(reference, parts):
    """Bağımsız beklenen değerler: yalnızca tam-sayı half-even oracle kullanılır."""
    rows = sorted(reference["measurements"], key=lambda r: r["target_pct"])
    peak = rows[-1]
    beklenen = {}
    if "data.12" in parts:
        beklenen["data.12"] = {
            r["target_pct"]: {
                "percent_of_measured_max_throughput": _ratio_oracle(100 * r["ssj_ops_s"], peak["ssj_ops_s"], 4),
                "percent_of_measured_max_power": _ratio_oracle(100 * r["power_w"], peak["power_w"], 4),
            }
            for r in rows
        }
    if "economics.03" in parts:
        beklenen["economics.03"] = {
            r["target_pct"]: {
                "joules_per_60s": 60 * r["power_w"],
                "joules_per_ssj_op": _ratio_oracle(r["power_w"], r["ssj_ops_s"], 9),
            }
            for r in rows
        }
    return beklenen


def _memory(token):
    req = urllib.request.Request(
        "https://api.github.com/repos/%s/contents/%s" % (REPO, MEMORY_PATH),
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "Authorization": "Bearer %s" % token,
            "User-Agent": "windmill-otonom-bulut",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    import base64
    return json.loads(base64.b64decode(payload["content"]).decode("utf-8"))


def _method_for(memory, goals):
    hedef = sorted(goals)
    for m in memory.get("methods", []):
        if sorted(m.get("goals", [])) == hedef:
            return m
    return None


def _calistir(method, reference):
    """Yöntemin order sırasına göre görevleri bağlamalarıyla yürütür."""
    parts = []
    islem = 0
    hata = 0
    hatalar = []
    tamamlanan = set()
    for tid in method["order"]:
        eksik = [d for d in method["dependencies"].get(tid, []) if d not in tamamlanan]
        if eksik:
            hata += 1
            hatalar.append({"task_id": tid, "hata": "bagimlilik_karsilanmadi", "eksik": eksik})
            continue
        baglama = method["bindings"].get(tid)
        fn = BINDINGS.get(baglama)
        if fn is None:
            hata += 1
            hatalar.append({"task_id": tid, "hata": "baglama_yok", "binding": baglama})
            continue
        try:
            islem += 1
            parts.append({"part": tid, "output": fn(reference)})
            tamamlanan.add(tid)
        except Exception as exc:
            hata += 1
            hatalar.append({"task_id": tid, "hata": "%s: %s" % (type(exc).__name__, exc)})
    return parts, islem, hata, hatalar


def main(
    github: dict = None,
    girdi: dict = None,
    goals: list[str] = None,
    yontem_hafizasi: dict = None,
) -> dict:
    """Aynı girdiyle AKTİF ve PASİF modu çalıştırır ve sayıları karşılaştırır."""
    hedefler = sorted(goals or ["data.05", "database.03", "data.12", "economics.03"])

    # Yöntem hafızası: repodan okunur (kopyalanmaz). Çağıran tanımı verdiyse o kullanılır.
    if yontem_hafizasi is None:
        token = (github or {}).get("token")
        if not token:
            raise ValueError("github kaynağı (token) ya da yontem_hafizasi gerekli")
        yontem_hafizasi = _memory(token)
    method = _method_for(yontem_hafizasi, hedefler)

    girdi_hash = hashlib.sha256(
        json.dumps(girdi, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    # ---- AKTİF: yöntem hafızası açık ----
    if method is None:
        aktif = {
            "mod": "aktif",
            "yontem_hafizasi": "acik",
            "yontem_bulundu": False,
            "islem": 0, "cikti": 0, "hata": 0,
            "parts": [], "hatalar": [],
            "iptal": True,
            "iptal_nedeni": "YONTEM_BULUNAMADI",
            "iptal_aciklamasi": IPTAL_NEDENI["YONTEM_BULUNAMADI"],
        }
        oracle_uyum = {"karsilastirilan_parca": 0, "uyumsuz": 0, "uyumlu": 0}
    else:
        parts, islem, hata, hatalar = _calistir(method, girdi)
        beklenen = _oracle(girdi, [p["part"] for p in parts])
        uyumsuz = 0
        karsilastirilan = 0
        for p in parts:
            b = beklenen.get(p["part"])
            if not b:
                continue
            for nokta in p["output"]["points"]:
                for alan, beklenen_deger in b[nokta["target_pct"]].items():
                    karsilastirilan += 1
                    if nokta.get(alan) != beklenen_deger:
                        uyumsuz += 1
        aktif = {
            "mod": "aktif",
            "yontem_hafizasi": "acik",
            "yontem_bulundu": True,
            "yontem": {
                "goals": method["goals"],
                "order": method["order"],
                "layers": method["layers"],
                "bindings": method["bindings"],
            },
            "islem": islem,
            "cikti": len(parts),
            "hata": hata + uyumsuz,
            "parts": [p["part"] for p in parts],
            "hatalar": hatalar,
            "iptal": False,
            "iptal_nedeni": None,
            "iptal_aciklamasi": None,
        }
        oracle_uyum = {
            "karsilastirilan_parca": karsilastirilan,
            "uyumlu": karsilastirilan - uyumsuz,
            "uyumsuz": uyumsuz,
        }

    # ---- PASİF: yöntem hafızası kapalı — aynı girdi, aynı hedefler ----
    pasif = {
        "mod": "pasif",
        "yontem_hafizasi": "kapali",
        "yontem_bulundu": False,
        "islem": 0,
        "cikti": 0,
        "hata": 0,
        "parts": [],
        "hatalar": [],
        "iptal": True,
        "iptal_nedeni": "BLOCKED_NO_VERIFIED_METHOD",
        "iptal_aciklamasi": IPTAL_NEDENI["BLOCKED_NO_VERIFIED_METHOD"],
    }

    return {
        "girdi": {
            "sha256": girdi_hash,
            "kaynak": "SPECpower yayımlanmış anlık görüntüsü (repo cloud_automation/reference_server.json)",
            "ayni_girdi_iki_modda": True,
        },
        "hedefler": hedefler,
        "yontem_hafizasi": {
            "kaynak": "%s@%s" % (REPO, MEMORY_PATH),
            "repodan_okundu": True,
            "yontem_sayisi": len(yontem_hafizasi.get("methods", [])),
        },
        "modlar": {"aktif": aktif, "pasif": pasif},
        "karsilastirma": {
            "aktif_islem": aktif["islem"],
            "pasif_islem": pasif["islem"],
            "aktif_cikti": aktif["cikti"],
            "pasif_cikti": pasif["cikti"],
            "aktif_hata": aktif["hata"],
            "pasif_hata": pasif["hata"],
            "aktif_iptal": aktif["iptal"],
            "pasif_iptal": pasif["iptal"],
            "pasif_iptal_nedeni": pasif["iptal_nedeni"],
            "oracle_uyumu": oracle_uyum,
        },
        "durustluk": {
            "canli_bulut_cagrisi": False,
            "kimlik_bilgisi_kullanimi_bulut_icin": False,
            "olculen_donanim_tuketimi": False,
            "sentetik_maruziyet": False,
            "odul_veya_ceza": False,
            "not": (
                "Bu koşu gerçek bir worker'da çalışan kod doğrulamasıdır; bulut işlemi, "
                "gerçek enerji ölçümü veya üretim kabulü değildir. Pasif modun sıfır çıktısı "
                "bir başarısızlık değil, tanımlı bir iptaldir (fail-closed)."
            ),
        },
    }
