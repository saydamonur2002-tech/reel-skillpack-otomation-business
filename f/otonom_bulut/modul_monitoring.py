"""monitoring kategorisi — İzleme ve denetim (10 görev). Kaynak: catalogs/cloud-automation-triplets.json.

Yürütücü bağlaması yoktur: kayıtlı görev BLOCKED_NO_EXECUTOR, tanınmayan kimlik
UNKNOWN_TASK döner. Ölçüm, günlük, alarm ve kesinti tespiti bir veri kaynağına
bağlanmadan bu modülde çalıştırılmaz; ölçülmemiş değer kesin diye sunulmaz.
"""
DOMAIN = "monitoring"
KAYNAK = "catalogs/cloud-automation-triplets.json"

TASKS = {
    "monitoring.01": ("Sistem ölçümlerini toplama", "CLOUD-G19"),
    "monitoring.02": ("Günlük kayıtlarını toplama", "CLOUD-G19"),
    "monitoring.03": ("İşlem izleme", "CLOUD-G19"),
    "monitoring.04": ("Hata tespiti", "CLOUD-G20"),
    "monitoring.05": ("Sağlık kontrolü", "CLOUD-G20"),
    "monitoring.06": ("Performans ölçümü", "CLOUD-G21"),
    "monitoring.07": ("Eşik denetimi", "CLOUD-G21"),
    "monitoring.08": ("Alarm oluşturma", "CLOUD-G21"),
    "monitoring.09": ("Kesinti tespiti", "CLOUD-G20"),
    "monitoring.10": ("Denetim kaydı oluşturma", "CLOUD-G34"),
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
