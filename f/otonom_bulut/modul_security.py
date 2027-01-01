"""security kategorisi — Kimlik ve güvenlik (10 görev). Kaynak: catalogs/cloud-automation-triplets.json.

Yürütücü bağlaması yoktur: kayıtlı görev BLOCKED_NO_EXECUTOR, tanınmayan kimlik
UNKNOWN_TASK döner. Kullanıcı/rol/anahtar/sertifika işlemleri ile erişim denetimi
bir yetki modeli tanımlanmadan bu modülde çalıştırılmaz; gizli bilgi okunmaz.
"""
DOMAIN = "security"
KAYNAK = "catalogs/cloud-automation-triplets.json"

TASKS = {
    "security.01": ("Kullanıcı yönetimi", "CLOUD-G13"),
    "security.02": ("Rol ve yetki atama", "CLOUD-G13"),
    "security.03": ("Kimlik doğrulama", "CLOUD-G13"),
    "security.04": ("Erişim denetimi", "CLOUD-G15"),
    "security.05": ("Anahtar yönetimi", "CLOUD-G14"),
    "security.06": ("Sertifika yönetimi", "CLOUD-G14"),
    "security.07": ("Şifreleme ve şifre çözme", "CLOUD-G14"),
    "security.08": ("Gizli bilgi yönetimi", "CLOUD-G33"),
    "security.09": ("Güvenlik açığı tarama", "CLOUD-G15"),
    "security.10": ("Güvenlik politikası doğrulama", "CLOUD-G15"),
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
