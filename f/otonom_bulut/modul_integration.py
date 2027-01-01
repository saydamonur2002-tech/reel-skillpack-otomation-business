"""integration kategorisi — Entegrasyon ve orkestrasyon (11 görev).

Kaynak: catalogs/cloud-automation-triplets.json (2026-12-29, catalog_only).

Yürütücü bağlaması yoktur: kayıtlı görev BLOCKED_NO_EXECUTOR, tanınmayan kimlik
UNKNOWN_TASK döner. Dış çağrı (API, webhook, kuyruk), yeniden deneme ve iş akışı
yürütme adımları yetki, idempotent işlem kimliği ve hata sözleşmesi tanımlanmadan
bu modülde çalıştırılmaz. integration.06 katalogda iki grupta (G27, G35) geçen
paylaşılan referanstır; tek yürütücü kaydı bu modüldür.
"""
DOMAIN = "integration"
KAYNAK = "catalogs/cloud-automation-triplets.json"

TASKS = {
    "integration.01": ("API çağırma", "CLOUD-G26"),
    "integration.02": ("Webhook çalıştırma", "CLOUD-G26"),
    "integration.03": ("Mesaj kuyruğu yönetimi", "CLOUD-G27"),
    "integration.04": ("Olay tetikleme", "CLOUD-G26"),
    "integration.05": ("Görev sıralama", "CLOUD-G27"),
    "integration.06": ("Görev zincirleme", "CLOUD-G27"),
    "integration.07": ("Eşzamanlı görev yürütme", "CLOUD-G28"),
    "integration.08": ("Bağımlılık denetimi", "CLOUD-G28"),
    "integration.09": ("Başarısız işlemi yeniden deneme", "CLOUD-G28"),
    "integration.10": ("Görev durumu saklama", "CLOUD-G35"),
    "integration.11": ("İş akışı yürütme", "CLOUD-G35"),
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
