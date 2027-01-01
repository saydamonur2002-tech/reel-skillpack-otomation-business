"""storage kategorisi — Depolama (9 görev).

Kaynak: saydamonur2002-tech/business-otomasion-deterministik-pack
        catalogs/cloud-automation-triplets.json (2026-12-29, catalog_only)

Bu kategoride yürütücü bağlaması olan görev yoktur. Kayıtlı her görev
BLOCKED_NO_EXECUTOR, tanınmayan kimlik UNKNOWN_TASK döner.
Nesne/blok depolama, dosya silme, yedekleme ve geri yükleme işlemleri
yetki, idempotent işlem kimliği ve doğrulama tanımlanmadan çalıştırılmaz.
"""
DOMAIN = "storage"
KAYNAK = "catalogs/cloud-automation-triplets.json"

TASKS = {
    "storage.01": ("Dosya yükleme, indirme, kopyalama ve silme", "CLOUD-G05"),
    "storage.02": ("Nesne depolama", "CLOUD-G04"),
    "storage.03": ("Blok depolama", "CLOUD-G04"),
    "storage.04": ("Dosya sistemi yönetimi", "CLOUD-G04"),
    "storage.05": ("Dosya sürümleme", "CLOUD-G05"),
    "storage.06": ("Arşivleme", "CLOUD-G05"),
    "storage.07": ("Yedekleme", "CLOUD-G06"),
    "storage.08": ("Veri geri yükleme", "CLOUD-G06"),
    "storage.09": ("Depolama kapasitesi yönetimi", "CLOUD-G06"),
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
        sonuc.append({
            "task_id": tid, "title": baslik, "group": grup,
            "status": "BLOCKED_NO_EXECUTOR",
        })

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
