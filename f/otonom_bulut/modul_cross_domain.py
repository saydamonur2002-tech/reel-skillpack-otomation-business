"""cross_domain — çapraz kategori gruplarının denetimi (CLOUD-G33, CLOUD-G34).

Kaynak: catalogs/cloud-automation-triplets.json (2026-12-29, catalog_only).
Katalogdaki 36 grubun ikisi kendi kategorisi dışına taşar:

  CLOUD-G33 Güvenli altyapı hazırlığı        security.08, deployment.10, deployment.11
  CLOUD-G34 Hizmet erişilebilirliği denetimi network.10, monitoring.10, continuity.07

Bu modül YENİ BİR YÜRÜTÜCÜ TANIMLAMAZ: her üye kendi kategori modülünde çalışır.
Buradaki tek iş, üyeyi sahip olduğu kategoriye ve grubuna işaret etmektir; böylece
çapraz grup görünümü, ikinci bir yürütme yolu üretmez. Tanınmayan kimlik UNKNOWN_TASK.
"""
DOMAIN = "cross_domain"
KAYNAK = "catalogs/cloud-automation-triplets.json"

GROUPS = {
    "CLOUD-G33": ("Güvenli altyapı hazırlığı", ("security.08", "deployment.10", "deployment.11")),
    "CLOUD-G34": ("Hizmet erişilebilirliği denetimi", ("network.10", "monitoring.10", "continuity.07")),
}

OWNER = {
    "security.08": "security",
    "deployment.10": "deployment",
    "deployment.11": "deployment",
    "network.10": "network",
    "monitoring.10": "monitoring",
    "continuity.07": "continuity",
}


def main(task_ids: list[str] = None, girdi: dict = None) -> dict:
    """Çapraz gruplardaki üyeleri sahip kategoriye işaret eder; yürütmez."""
    sonuc = []
    for tid in task_ids or []:
        sahip = OWNER.get(tid)
        if sahip is None:
            sonuc.append({"task_id": tid, "status": "UNKNOWN_TASK", "domain": DOMAIN})
            continue
        gruplar = [gid for gid, (_, uyeler) in GROUPS.items() if tid in uyeler]
        sonuc.append({
            "task_id": tid,
            "status": "ROUTED_TO_OWNER",
            "owner_domain": sahip,
            "owner_module": "modul_" + sahip,
            "groups": gruplar,
            "executed": False,
        })

    return {
        "domain": DOMAIN,
        "source": KAYNAK,
        "bound": [],
        "results": sonuc,
        "summary": {
            "ok": 0,
            "routed_to_owner": sum(1 for r in sonuc if r["status"] == "ROUTED_TO_OWNER"),
            "unknown": sum(1 for r in sonuc if r["status"] == "UNKNOWN_TASK"),
        },
        "note": "Bu modül yürütücü çoğaltmaz; üye yalnızca kendi kategori modülünde çalışır.",
    }
