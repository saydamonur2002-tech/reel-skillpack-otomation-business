"""Otonom bulut — katalog yönlendiricisi (router).

Kaynak katalog (okunur, değiştirilmez):
  saydamonur2002-tech/business-otomasion-deterministik-pack
  catalogs/cloud-automation-triplets.json — 2026-12-29, status: catalog_only
  36 grup, 11 kategori, 108 üye yuvası, 106 benzersiz görev, 2 paylaşılan referans.

Bu adım hiçbir görevi çalıştırmaz. Yalnızca:
  1. istenen görev kimliklerini kayıtlı 106 kimlikle karşılaştırır,
  2. bilinenleri ait oldukları kategori modülüne dağıtır (girdi sırası korunur),
  3. tanınmayanları UNKNOWN_TASK olarak raporlar,
  4. çapraz kategori gruplarını (CLOUD-G33, CLOUD-G34) sahiplerine işaret eder.

task_ids verilmezse hiçbir şey yönlendirilmez; yalnızca katalog künyesi döner.
"""
from collections import OrderedDict

KAYNAK = "catalogs/cloud-automation-triplets.json"
KAYNAK_REPO = "saydamonur2002-tech/business-otomasion-deterministik-pack"
KATALOG_DURUMU = "catalog_only"

KATEGORILER = (
    "compute", "storage", "database", "network", "security", "deployment",
    "monitoring", "data", "integration", "economics", "continuity",
)

# task_id -> (kategori, başlık, grup)
REGISTRY = {
    # compute — Hesaplama (9)
    "compute.01": ("compute", "Sanal makine oluşturma, başlatma, durdurma ve silme", "CLOUD-G01"),
    "compute.02": ("compute", "Konteyner oluşturma ve çalıştırma", "CLOUD-G01"),
    "compute.03": ("compute", "İşlemci ve RAM tahsisi", "CLOUD-G02"),
    "compute.04": ("compute", "GPU tahsisi", "CLOUD-G02"),
    "compute.05": ("compute", "Sunucusuz fonksiyon çalıştırma", "CLOUD-G01"),
    "compute.06": ("compute", "Toplu işlem yürütme", "CLOUD-G03"),
    "compute.07": ("compute", "Paralel işlem yürütme", "CLOUD-G03"),
    "compute.08": ("compute", "Kaynak ölçeklendirme", "CLOUD-G02"),
    "compute.09": ("compute", "İşlem zamanlama", "CLOUD-G03"),
    # storage — Depolama (9)
    "storage.01": ("storage", "Dosya yükleme, indirme, kopyalama ve silme", "CLOUD-G05"),
    "storage.02": ("storage", "Nesne depolama", "CLOUD-G04"),
    "storage.03": ("storage", "Blok depolama", "CLOUD-G04"),
    "storage.04": ("storage", "Dosya sistemi yönetimi", "CLOUD-G04"),
    "storage.05": ("storage", "Dosya sürümleme", "CLOUD-G05"),
    "storage.06": ("storage", "Arşivleme", "CLOUD-G05"),
    "storage.07": ("storage", "Yedekleme", "CLOUD-G06"),
    "storage.08": ("storage", "Veri geri yükleme", "CLOUD-G06"),
    "storage.09": ("storage", "Depolama kapasitesi yönetimi", "CLOUD-G06"),
    # database — Veritabanı (9)
    "database.01": ("database", "Veritabanı oluşturma", "CLOUD-G07"),
    "database.02": ("database", "Kayıt ekleme, okuma, güncelleme ve silme", "CLOUD-G08"),
    "database.03": ("database", "Sorgu çalıştırma", "CLOUD-G08"),
    "database.04": ("database", "İndeks oluşturma", "CLOUD-G08"),
    "database.05": ("database", "Veri çoğaltma", "CLOUD-G09"),
    "database.06": ("database", "Veri taşıma", "CLOUD-G07"),
    "database.07": ("database", "Veritabanı yedekleme", "CLOUD-G09"),
    "database.08": ("database", "Önbellek yönetimi", "CLOUD-G09"),
    "database.09": ("database", "Şema yönetimi", "CLOUD-G07"),
    # network — Ağ (10)
    "network.01": ("network", "Sanal ağ oluşturma", "CLOUD-G10"),
    "network.02": ("network", "IP adresi tahsisi", "CLOUD-G10"),
    "network.03": ("network", "DNS yönetimi", "CLOUD-G10"),
    "network.04": ("network", "Trafik yönlendirme", "CLOUD-G11"),
    "network.05": ("network", "Yük dengeleme", "CLOUD-G11"),
    "network.06": ("network", "VPN yönetimi", "CLOUD-G12"),
    "network.07": ("network", "Port yönetimi", "CLOUD-G12"),
    "network.08": ("network", "Güvenlik duvarı yönetimi", "CLOUD-G12"),
    "network.09": ("network", "İçerik dağıtımı", "CLOUD-G11"),
    "network.10": ("network", "Ağ bağlantısı denetimi", "CLOUD-G34"),
    # security — Kimlik ve güvenlik (10)
    "security.01": ("security", "Kullanıcı yönetimi", "CLOUD-G13"),
    "security.02": ("security", "Rol ve yetki atama", "CLOUD-G13"),
    "security.03": ("security", "Kimlik doğrulama", "CLOUD-G13"),
    "security.04": ("security", "Erişim denetimi", "CLOUD-G15"),
    "security.05": ("security", "Anahtar yönetimi", "CLOUD-G14"),
    "security.06": ("security", "Sertifika yönetimi", "CLOUD-G14"),
    "security.07": ("security", "Şifreleme ve şifre çözme", "CLOUD-G14"),
    "security.08": ("security", "Gizli bilgi yönetimi", "CLOUD-G33"),
    "security.09": ("security", "Güvenlik açığı tarama", "CLOUD-G15"),
    "security.10": ("security", "Güvenlik politikası doğrulama", "CLOUD-G15"),
    # deployment — Yazılım dağıtımı (11)
    "deployment.01": ("deployment", "Kaynak kodu alma", "CLOUD-G16"),
    "deployment.02": ("deployment", "Bağımlılık kurma", "CLOUD-G16"),
    "deployment.03": ("deployment", "Kod derleme", "CLOUD-G16"),
    "deployment.04": ("deployment", "Test çalıştırma", "CLOUD-G17"),
    "deployment.05": ("deployment", "Paket oluşturma", "CLOUD-G17"),
    "deployment.06": ("deployment", "Paket yayımlama", "CLOUD-G17"),
    "deployment.07": ("deployment", "Uygulama dağıtma", "CLOUD-G18"),
    "deployment.08": ("deployment", "Sürüm güncelleme", "CLOUD-G18"),
    "deployment.09": ("deployment", "Önceki sürüme dönme", "CLOUD-G18"),
    "deployment.10": ("deployment", "Ortam yapılandırma", "CLOUD-G33"),
    "deployment.11": ("deployment", "Altyapı sağlama", "CLOUD-G33"),
    # monitoring — İzleme ve denetim (10)
    "monitoring.01": ("monitoring", "Sistem ölçümlerini toplama", "CLOUD-G19"),
    "monitoring.02": ("monitoring", "Günlük kayıtlarını toplama", "CLOUD-G19"),
    "monitoring.03": ("monitoring", "İşlem izleme", "CLOUD-G19"),
    "monitoring.04": ("monitoring", "Hata tespiti", "CLOUD-G20"),
    "monitoring.05": ("monitoring", "Sağlık kontrolü", "CLOUD-G20"),
    "monitoring.06": ("monitoring", "Performans ölçümü", "CLOUD-G21"),
    "monitoring.07": ("monitoring", "Eşik denetimi", "CLOUD-G21"),
    "monitoring.08": ("monitoring", "Alarm oluşturma", "CLOUD-G21"),
    "monitoring.09": ("monitoring", "Kesinti tespiti", "CLOUD-G20"),
    "monitoring.10": ("monitoring", "Denetim kaydı oluşturma", "CLOUD-G34"),
    # data — Veri işleme (12)
    "data.01": ("data", "Veri toplama", "CLOUD-G22"),
    "data.02": ("data", "Veri ayrıştırma", "CLOUD-G22"),
    "data.03": ("data", "Veri temizleme", "CLOUD-G23"),
    "data.04": ("data", "Veri dönüştürme", "CLOUD-G23"),
    "data.05": ("data", "Veri doğrulama", "CLOUD-G24"),
    "data.06": ("data", "Veri filtreleme", "CLOUD-G24"),
    "data.07": ("data", "Veri birleştirme", "CLOUD-G25"),
    "data.08": ("data", "Veri sınıflandırma", "CLOUD-G24"),
    "data.09": ("data", "Akış verisi işleme", "CLOUD-G25"),
    "data.10": ("data", "Veri aktarımı", "CLOUD-G22"),
    "data.11": ("data", "Veri biçimi dönüştürme", "CLOUD-G23"),
    "data.12": ("data", "Rapor oluşturma", "CLOUD-G25"),
    # integration — Entegrasyon ve orkestrasyon (11)
    "integration.01": ("integration", "API çağırma", "CLOUD-G26"),
    "integration.02": ("integration", "Webhook çalıştırma", "CLOUD-G26"),
    "integration.03": ("integration", "Mesaj kuyruğu yönetimi", "CLOUD-G27"),
    "integration.04": ("integration", "Olay tetikleme", "CLOUD-G26"),
    "integration.05": ("integration", "Görev sıralama", "CLOUD-G27"),
    "integration.06": ("integration", "Görev zincirleme", "CLOUD-G27"),
    "integration.07": ("integration", "Eşzamanlı görev yürütme", "CLOUD-G28"),
    "integration.08": ("integration", "Bağımlılık denetimi", "CLOUD-G28"),
    "integration.09": ("integration", "Başarısız işlemi yeniden deneme", "CLOUD-G28"),
    "integration.10": ("integration", "Görev durumu saklama", "CLOUD-G35"),
    "integration.11": ("integration", "İş akışı yürütme", "CLOUD-G35"),
    # economics — Ekonomik kaynak yönetimi (8)
    "economics.01": ("economics", "Kaynak tüketimi ölçme", "CLOUD-G29"),
    "economics.02": ("economics", "İşlem maliyeti hesaplama", "CLOUD-G29"),
    "economics.03": ("economics", "Enerji tüketimi ölçme", "CLOUD-G29"),
    "economics.04": ("economics", "Kota yönetimi", "CLOUD-G30"),
    "economics.05": ("economics", "Bütçe denetimi", "CLOUD-G30"),
    "economics.06": ("economics", "Faturalandırma", "CLOUD-G30"),
    "economics.07": ("economics", "Kullanılmayan kaynakları tespit etme", "CLOUD-G36"),
    "economics.08": ("economics", "Kaynak kullanımını optimize etme", "CLOUD-G36"),
    # continuity — Sistem sürekliliği (7)
    "continuity.01": ("continuity", "Otomatik yeniden başlatma", "CLOUD-G31"),
    "continuity.02": ("continuity", "Arızalı kaynağı değiştirme", "CLOUD-G31"),
    "continuity.03": ("continuity", "Yedek sisteme geçiş", "CLOUD-G31"),
    "continuity.04": ("continuity", "Felaket kurtarma", "CLOUD-G32"),
    "continuity.05": ("continuity", "Sistem durumunu eşitleme", "CLOUD-G32"),
    "continuity.06": ("continuity", "Veri bütünlüğü doğrulama", "CLOUD-G32"),
    "continuity.07": ("continuity", "Hizmet sürekliliği denetimi", "CLOUD-G34"),
}

# Çapraz kategori grupları: kendi kategorisi dışında ikinci bir grupta da duran üyeler.
CROSS_GROUPS = {
    "CLOUD-G33": ("Güvenli altyapı hazırlığı", ("security.08", "deployment.10", "deployment.11")),
    "CLOUD-G34": ("Hizmet erişilebilirliği denetimi", ("network.10", "monitoring.10", "continuity.07")),
}

SHARED_REFERENCES = ("integration.06", "economics.01")

# EKSİK YÜRÜTÜCÜ BAĞLANTILARI — repodaki cloud_automation/verified_methods.json
# yöntem tanımlarının `dependencies` alanı (dört bağlı pilot). Bu bağımlılıklar
# YENİ YÜRÜTÜCÜ TANIMLAMAZ; yalnızca mevcut bağlamaların çalışma sırasını zorunlu
# kılar: database.03 data.05'ten, data.12 ve economics.03 database.03'ten sonra.
BAGIMLILIK = {
    "database.03": ("data.05",),
    "data.12": ("database.03",),
    "economics.03": ("database.03",),
}


def _derinlik(tid):
    """Küresel bağımlılık grafiğindeki katman derinliği.

    data.05 = 0, database.03 = 1, data.12 = 2, economics.03 = 2; bağımsız görevler 0.
    Kategori içi sıralamada bağımlılık böylece kendi kategorisinde de önce gelir.
    """
    bagimlilar = BAGIMLILIK.get(tid, ())
    if not bagimlilar:
        return 0
    return 1 + max(_derinlik(b) for b in bagimlilar)


def _topolojik_sirala(ids):
    """Bağımlılık derinliğine göre sıralar; eşit derinlikte girdi sırası korunur."""
    return sorted(ids, key=_derinlik)


def _kunye():
    return {
        "source_repo": KAYNAK_REPO,
        "source_file": KAYNAK,
        "catalog_status": KATALOG_DURUMU,
        "groups": 36,
        "domains": len(KATEGORILER),
        "unique_tasks": len(REGISTRY),
        "member_slots": 108,
        "shared_references": list(SHARED_REFERENCES),
    }


def main(task_ids: list[str] = None) -> dict:
    """Kimlikleri doğrular ve kategori modüllerine dağıtır; hiçbir görevi çalıştırmaz."""
    if not task_ids:
        # Veri yok: yalnızca katalog künyesi döner, yönlendirme yapılmaz.
        return {
            "catalog": _kunye(),
            "requested": [],
            "by_domain": {},
            "cross_domain": {},
            "unknown": [],
            "routed": 0,
            "duplicates_removed": 0,
            "note": "task_ids verilmedi; hiçbir görev yönlendirilmedi.",
        }

    if not isinstance(task_ids, list) or any(not isinstance(t, str) for t in task_ids):
        raise ValueError("task_ids bir dize listesi olmalı")

    dagitilan = OrderedDict()
    bilinmeyen = []
    gorulen = set()
    yineleme = 0

    for tid in task_ids:
        if tid in gorulen:
            yineleme += 1
            continue
        gorulen.add(tid)
        kayit = REGISTRY.get(tid)
        if kayit is None:
            bilinmeyen.append({"task_id": tid, "status": "UNKNOWN_TASK"})
            continue
        kategori = kayit[0]
        dagitilan.setdefault(kategori, []).append(tid)

    # Bağımlılığı istenmemiş ama gereken görevler: bağımlı görevin GERÇEK yürütücüsü
    # çalışabilsin diye yönlendirmeye eklenir. Yeni yürütücü tanımlanmaz; var olan
    # bağlama (data.05 / database.03) kendi modülünde çalıştırılır.
    eklenen = []
    while True:
        yeni = False
        for tid in list(gorulen):
            for bagimli in BAGIMLILIK.get(tid, ()):
                if bagimli in gorulen or bagimli not in REGISTRY:
                    continue
                gorulen.add(bagimli)
                dagitilan.setdefault(REGISTRY[bagimli][0], []).append(bagimli)
                eklenen.append({"task_id": bagimli, "required_by": tid})
                yeni = True
        if not yeni:
            break

    # Her kategori listesi bağımlılık sırasına göre sıralanır (bağımlılık önce gelir).
    for kategori in list(dagitilan):
        dagitilan[kategori] = _topolojik_sirala(dagitilan[kategori])

    # KATMANLAR: bağımsız görevler aynı katmanda (eş zamanlı), bağımlı görev
    # bağımlılığının bir alt katmanında (çıktıyı bekler). verified_methods.json
    # katman mantığıyla aynı: [data.05] -> [database.03] -> [data.12, economics.03].
    katmanlar = OrderedDict()
    for kategori in KATEGORILER:
        for tid in dagitilan.get(kategori, []):
            katman = str(_derinlik(tid))
            katmanlar.setdefault(katman, OrderedDict()).setdefault(kategori, []).append(tid)
    katmanlar = OrderedDict(
        (k, OrderedDict((d, katmanlar[k][d]) for d in KATEGORILER if d in katmanlar[k]))
        for k in sorted(katmanlar, key=int)
    )

    # Yalnızca istenen üyeleri taşıyan çapraz grup görünümü.
    capraz = {}
    for grup_id, (ad, uyeler) in CROSS_GROUPS.items():
        istenen = [u for u in uyeler if u in gorulen]
        if istenen:
            capraz[grup_id] = {
                "name": ad,
                "tasks": istenen,
                "owner_domain": REGISTRY[istenen[0]][0],
            }

    return {
        "catalog": _kunye(),
        "requested": list(gorulen),
        "by_domain": {k: dagitilan[k] for k in KATEGORILER if k in dagitilan},
        # Katman görünümü: aynı katmandakiler bağımsız (eş zamanlı), üst katman
        # alt katmandaki bağımlılığın çıktısını bekler.
        "katmanlar": katmanlar,
        "cross_domain": capraz,
        "unknown": bilinmeyen,
        "routed": sum(len(v) for v in dagitilan.values()),
        "duplicates_removed": yineleme,
        "bagimliliklar_eklendi": eklenen,
        "note": "Yönlendirme görev çalıştırmaz; her kategori modülü kendi bağlamasını denetler.",
    }
