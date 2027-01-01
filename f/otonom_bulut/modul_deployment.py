"""deployment kategorisi — Yazılım dağıtımı (11 görev). Kaynak: catalogs/cloud-automation-triplets.json.

Yürütücü bağlaması yoktur: kayıtlı görev BLOCKED_NO_EXECUTOR, tanınmayan kimlik
UNKNOWN_TASK döner. Derleme, paketleme, yayımlama ve dağıtma adımları bir ortam,
yetki ve geri dönüş prosedürü tanımlanmadan bu modülde çalıştırılmaz.
"""
DOMAIN = "deployment"
KAYNAK = "catalogs/cloud-automation-triplets.json"

TASKS = {
    "deployment.01": ("Kaynak kodu alma", "CLOUD-G16"),
    "deployment.02": ("Bağımlılık kurma", "CLOUD-G16"),
    "deployment.03": ("Kod derleme", "CLOUD-G16"),
    "deployment.04": ("Test çalıştırma", "CLOUD-G17"),
    "deployment.05": ("Paket oluşturma", "CLOUD-G17"),
    "deployment.06": ("Paket yayımlama", "CLOUD-G17"),
    "deployment.07": ("Uygulama dağıtma", "CLOUD-G18"),
    "deployment.08": ("Sürüm güncelleme", "CLOUD-G18"),
    "deployment.09": ("Önceki sürüme dönme", "CLOUD-G18"),
    "deployment.10": ("Ortam yapılandırma", "CLOUD-G33"),
    "deployment.11": ("Altyapı sağlama", "CLOUD-G33"),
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
