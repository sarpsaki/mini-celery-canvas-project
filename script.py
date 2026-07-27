import argparse
import os
import re

import pandas as pd
# PROJENİN YAPISIYLA ALAKASI YOK , FARKLI BİR İŞ İÇİN KULLANDIM !!!!!!
# Sınıf adı -> modelin sabit cevap metni
SINIF_CEVAPLARI = {
    "Beğeni": "Merhaba, uygulamamızı beğenmeniz bizi çok mutlu etti. Görüşlerinizi bizimle paylaştığınız için teşekkür ederiz.",
    "Olumsuz": "Merhaba, uygulamamızda memnun olmadığınız ya da geliştirilmesini istediğiniz ürün/menü bilgisi paylaşırsanız, uygulamamızı geliştirici adımlar atabiliriz. Her zaman daha iyisini sunmak için buradayız.",
    "Hem olumlu hem olumsuz": "Merhaba, geri bildiriminiz için teşekkür ederiz. İşCep'i, sizler için kişiselleştirilebilir ve kullanıcı dostu hale getirmeyi amaçladık. Sizden gelen yorumlarla iyileştirmeler yapmaya devam edeceğiz.",
    "Öneri": "Merhaba, değerli öneriniz için teşekkür ederiz. Sizi dinlemek ve uygulamamızı birlikte geliştirmek bizim için çok önemli. Önerinizi ilgili ekibimize ilettik.",
    "İletişim Formu": "Merhaba, konuyu detaylıca incelemek ve size yardımcı olmak isteriz. Dilerseniz @IsBankasiDestek X hesabımız üzerinden DM ile ya da www.isbank.com.tr / İletişim Formu adresinden bize ulaşabilirsiniz.",
    "Karışık": "Merhaba, İşCep'te aradığınızı bulabilmek için alt menüdeki İşlemler bölümünü inceleyebilir, Maxi'ye sorabilir ya da İşCep'te Ara özelliğiyle hızlıca sonuca ulaşabilirsiniz.",
    "Memnuniyet": "Merhaba, memnuniyetinizi bizimle paylaştığınız için teşekkür eder, iyi günler dileriz.",
}


def normalize(metin):
    """Metni normalize eder: baş/son boşlukları kırpar, çoklu boşlukları tek boşluğa indirir."""
    if not isinstance(metin, str):
        return ""
    metin = metin.strip()
    metin = re.sub(r"\s+", " ", metin)
    return metin


def normalize_ic_case(metin):
    """Case-insensitive karşılaştırma için normalize eder."""
    return normalize(metin).lower()


def bosluksuz(metin):
    """Tüm boşlukları kaldırır (en gevşek karşılaştırma için)."""
    return re.sub(r"\s+", "", normalize_ic_case(metin))


# Normalize edilmiş cevap -> sınıf adı eşleştirme tabloları
ESLESME_TAM = {normalize_ic_case(cevap): sinif for sinif, cevap in SINIF_CEVAPLARI.items()}
ESLESME_BOSLUKSUZ = {bosluksuz(cevap): sinif for sinif, cevap in SINIF_CEVAPLARI.items()}


def sinif_bul(cevap):
    """Verilen model cevabına karşılık gelen sınıf adını döndürür. Bulamazsa None."""
    if not isinstance(cevap, str) or not cevap.strip():
        return None

    norm = normalize_ic_case(cevap)

    # 1) Tam eşleşme (case-insensitive + whitespace normalize)
    if norm in ESLESME_TAM:
        return ESLESME_TAM[norm]

    # 2) Boşluksuz karşılaştırma (en gevşek)
    nb = bosluksuz(cevap)
    if nb in ESLESME_BOSLUKSUZ:
        return ESLESME_BOSLUKSUZ[nb]

    # 3) Cevap, sabit metni tam olarak içeriyor mu?
    for sinif, sabit_cevap in SINIF_CEVAPLARI.items():
        if normalize_ic_case(sabit_cevap) in norm:
            return sinif

    return None


def main():
    parser = argparse.ArgumentParser(
        description="Excel'deki model cevaplarını sınıflandırır ve tekrarlı satırları siler."
    )
    parser.add_argument("girdi", help="Girdi Excel dosyasının yolu (.xlsx)")
    parser.add_argument(
        "-o", "--cikti",
        help="Çıktı Excel dosyasının yolu (belirtilmezse girdi adının sonuna '_siniflandirilmis' eklenir)",
    )
    args = parser.parse_args()

    girdi_yolu = args.girdi
    if not os.path.isfile(girdi_yolu):
        print(f"HATA: '{girdi_yolu}' dosyası bulunamadı.")
        return

    if args.cikti:
        cikti_yolu = args.cikti
    else:
        dizin, dosya = os.path.split(girdi_yolu)
        ad, uzanti = os.path.splitext(dosya)
        cikti_yolu = os.path.join(dizin, f"{ad}_siniflandirilmis{uzanti}")

    # Excel'i oku
    df = pd.read_excel(girdi_yolu)

    if df.shape[1] < 2:
        print("HATA: Excel dosyasında en az 2 sütun olmalı (yorum + model cevabı).")
        return

    sutun_yorum = df.columns[0]
    sutun_cevap = df.columns[1]
    print(f"Okundu: {girdi_yolu} — {len(df)} satır, sütunlar: {list(df.columns)}")

    # Tekrarlı satırları sil (sadece ilk iki sütuna göre)
    eski_sayi = len(df)
    df = df.drop_duplicates(subset=[sutun_yorum, sutun_cevap]).reset_index(drop=True)
    silinen = eski_sayi - len(df)
    print(f"Tekrarlı satır kaldırıldı: {silinen} adet. Kalan satır: {len(df)}")

    # Sınıf sütununu ekle
    df["Sınıf"] = df[sutun_cevap].apply(sinif_bul)

    # Eşleşmeyen satırlar için uyarı
    eslesmeyen = df[df["Sınıf"].isna()]
    if len(eslesmeyen) > 0:
        print(f"UYARI: {len(eslesmeyen)} satırın cevabı sınıflandırılamadı (Sınıf sütunu boş).")
        print("Bu satırları çıktı dosyasında manuel kontrol edebilirsiniz.")
    else:
        print("Tüm satırlar başarıyla sınıflandırıldı.")

    # Dağılım bilgisi
    print("\nSınıf dağılımı:")
    print(df["Sınıf"].value_counts(dropna=False).to_string())

    # Çıktıyı kaydet
    df.to_excel(cikti_yolu, index=False)
    print(f"\nÇıktı kaydedildi: {cikti_yolu}")


if __name__ == "__main__":
    main()