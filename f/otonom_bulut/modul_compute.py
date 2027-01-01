"""compute kategorisi — Hesaplama (9 görev).

Kaynak: saydamonur2002-tech/business-otomasion-deterministik-pack
        catalogs/cloud-automation-triplets.json (2026-12-29, catalog_only)

Bu kategoride yürütücü bağlaması olan görev yoktur. Kayıtlı her görev
BLOCKED_NO_EXECUTOR, tanınmayan kimlik UNKNOWN_TASK döner.
Bulut API çağrısı, kimlik bilgisi kullanımı, ağ erişimi ve yazma işlemi yapılmaz;
bir görevin yürütücüsü olmadığı için sonucu da kesin diye sunulmaz.
"""
DOMAIN = "compute"
KAYNAK = "catalogs/cloud-automation-triplets.json"

TASKS = {
    "compute.01": ("Sanal makine oluşturma, başlatma, durdurma ve silme", "CLOUD-G01"),
    "compute.02": ("Konteyner oluşturma ve çalıştırma", "CLOUD-G01"),
    "compute.03": ("İşlemci ve RAM tahsisi", "CLOUD-G02"),
    "compute.04": ("GPU tahsisi", "CLOUD-G02"),
    "compute.05": ("Sunucusuz fonksiyon çalıştırma", "CLOUD-G01"),
    "compute.06": ("Toplu işlem yürütme", "CLOUD-G03"),
    "compute.07": ("Paralel işlem yürütme", "CLOUD-G03"),
    "compute.08": ("Kaynak ölçeklendirme", "CLOUD-G02"),
    "compute.09": ("İşlem zamanlama", "CLOUD-G03"),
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
