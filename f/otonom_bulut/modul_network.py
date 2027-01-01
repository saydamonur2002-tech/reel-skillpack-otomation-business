"""network kategorisi — Ağ (10 görev). Kaynak: catalogs/cloud-automation-triplets.json (catalog_only).

Yürütücü bağlaması yoktur: kayıtlı görev BLOCKED_NO_EXECUTOR, tanınmayan kimlik
UNKNOWN_TASK döner. Ağ değişikliği, DNS, yönlendirme ve güvenlik duvarı işlemleri
yetki + doğrulama olmadan yürütülmez.
"""
DOMAIN = "network"
KAYNAK = "catalogs/cloud-automation-triplets.json"

TASKS = {
    "network.01": ("Sanal ağ oluşturma", "CLOUD-G10"),
    "network.02": ("IP adresi tahsisi", "CLOUD-G10"),
    "network.03": ("DNS yönetimi", "CLOUD-G10"),
    "network.04": ("Trafik yönlendirme", "CLOUD-G11"),
    "network.05": ("Yük dengeleme", "CLOUD-G11"),
    "network.06": ("VPN yönetimi", "CLOUD-G12"),
    "network.07": ("Port yönetimi", "CLOUD-G12"),
    "network.08": ("Güvenlik duvarı yönetimi", "CLOUD-G12"),
    "network.09": ("İçerik dağıtımı", "CLOUD-G11"),
    "network.10": ("Ağ bağlantısı denetimi", "CLOUD-G34"),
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
