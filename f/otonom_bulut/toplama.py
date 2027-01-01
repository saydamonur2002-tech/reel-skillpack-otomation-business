"""Otonom bulut — katman toplayıcısı.

Yatay yapıda 12 kategori korunur; bağımsız görevler aynı katmanda eş zamanlı
çalışır, bağımlı görev kendi katmanında bağımlılığının çıktısını bekler. Bu yüzden
aynı kategori birden çok katmanda görünebilir (örn. data: katman 0'da data.05,
katman 2'de data.12). Toplayıcı bu parçaları KATEGORİ BAŞINA BİRLEŞTİRİR;
önceki sürüm gibi üzerine yazmaz.

Hiçbir görev çalıştırmaz, hiçbir sonucu yorumlamaz: yalnızca modüllerin kendi
beyan ettiği sayıları toplar.
"""
from collections import OrderedDict

KATEGORILER = (
    "compute", "storage", "database", "network", "security", "deployment",
    "monitoring", "data", "integration", "economics", "continuity", "cross_domain",
)
SAYILAR = ("ok", "blocked", "unknown", "error", "routed_to_owner")


def main(sonuclar: list[dict] = None) -> dict:
    """Katman sonuçlarını kategori başına birleştirip sayı dökümüne çevirir."""
    docum = OrderedDict()
    toplam = {k: 0 for k in SAYILAR}
    parca_sayisi = 0

    for s in sonuclar or []:
        if not isinstance(s, dict) or "domain" not in s:
            continue
        domain = s["domain"]
        ozet = s.get("summary", {}) or {}
        parca_sayisi += 1

        kayit = docum.get(domain)
        if kayit is None:
            kayit = {
                "domain": domain,
                "bound": [],
                "katman_parcasi": 0,
                "sayi": {k: 0 for k in SAYILAR},
                "gorevler": [],
            }
            docum[domain] = kayit

        kayit["katman_parcasi"] += 1
        for b in s.get("bound", []) or []:
            if b not in kayit["bound"]:
                kayit["bound"].append(b)
        for k in SAYILAR:
            v = ozet.get(k, 0) or 0
            if v:
                kayit["sayi"][k] += v
        for r in s.get("results") or []:
            kayit["gorevler"].append({"task_id": r.get("task_id"), "status": r.get("status")})
        for k in SAYILAR:
            toplam[k] += ozet.get(k, 0) or 0

    kategoriler = [docum[k] for k in KATEGORILER if k in docum]
    gorulen = set(docum)
    return {
        "kategori_sayisi": len(kategoriler),
        "parca_sayisi": parca_sayisi,
        "calisan_kategoriler": [k["domain"] for k in kategoriler],
        "istenmeyen_kategoriler": [k for k in KATEGORILER if k not in gorulen],
        "toplam": toplam,
        "kategoriler": kategoriler,
        "not": (
            "Sayılar kategori modüllerinin kendi beyanıdır. Aynı kategorinin farklı "
            "katmanlardaki parçaları burada birleştirilir; bağımsız kategoriler eş "
            "zamanlı, bağımlı görevler kendi katmanında çalışır."
        ),
    }
