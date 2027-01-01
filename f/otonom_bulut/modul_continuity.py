"""continuity kategorisi — Sistem sürekliliği (7 görev).

Kaynak: catalogs/cloud-automation-triplets.json (2026-12-29, catalog_only).

Yürütücü bağlaması yoktur: kayıtlı görev BLOCKED_NO_EXECUTOR, tanınmayan kimlik
UNKNOWN_TASK döner. Yeniden başlatma, kaynak değiştirme, yedek sisteme geçiş ve
felaket kurtarma işlemleri gerçek altyapı yetkisi ve geri dönüş prosedürü olmadan
bu modülde çalıştırılmaz.
"""
DOMAIN = "continuity"
KAYNAK = "catalogs/cloud-automation-triplets.json"

TASKS = {
    "continuity.01": ("Otomatik yeniden başlatma", "CLOUD-G31"),
    "continuity.02": ("Arızalı kaynağı değiştirme", "CLOUD-G31"),
    "continuity.03": ("Yedek sisteme geçiş", "CLOUD-G31"),
    "continuity.04": ("Felaket kurtarma", "CLOUD-G32"),
    "continuity.05": ("Sistem durumunu eşitleme", "CLOUD-G32"),
    "continuity.06": ("Veri bütünlüğü doğrulama", "CLOUD-G32"),
    "continuity.07": ("Hizmet sürekliliği denetimi", "CLOUD-G34"),
}

BOUND = {}


def main(task_ids: list[str] = None, girdi: dict = None) -> dict:
    """İstenen görevleri adlandırır ve yürütücü olmadığını açıkça bildirir."""
    sonuc = []
    for tid in task_ids or []:
        if tid not in TASKS:
            sonuc.append({"task_id": tid, "status": "UNKNOWN_TASK", "domain": DOMAIN})
            continue
        baslik, grup = TASKS[tid]
        sonuc.append({"task_id": tid, "title": baslik, "group": grup, "status": "BLOCKED_NO_EXECUTOR"})

    return {
        "domain": DOMAIN,
        "source": KAYNAK,
        "bound": [],
        "results": sonuc,
        "summary": {
            "ok": 0,
            "blocked": sum(1 for r in sonuc if r["status"] == "BLOCKED_NO_EXECUTOR"),
            "unknown": sum(1 for r in sonuc if r["status"] == "UNKNOWN_TASK"),
            "error": 0,
        },
    }
