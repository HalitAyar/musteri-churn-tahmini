# Veriyi PostgreSQL'den çekip modeli eğiten, sonuçları tekrar veritabanina yazan script.

import time
import pandas as pd
from sqlalchemy import text
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix

from baglanti import baglanti_al

# 3 tabloyu JOIN ile birlestirip modele lazim olan veriyi cekiyoruz
VERI_SORGUSU = """
SELECT m.musteri_id, m.cinsiyet, m.yasli_mi, m.partneri_var, m.bakmakla_yukumlu,
       a.kullanim_suresi, a.sozlesme_tipi, a.kagitsiz_fatura, a.odeme_yontemi,
       a.aylik_ucret, a.toplam_ucret, a.ayrildi_mi,
       h.telefon_hizmeti, h.coklu_hat, h.internet_hizmeti, h.online_guvenlik,
       h.online_yedekleme, h.cihaz_koruma, h.teknik_destek, h.tv_yayini, h.film_yayini
FROM musteriler m
JOIN abonelikler a ON m.musteri_id = a.musteri_id
JOIN hizmetler h ON m.musteri_id = h.musteri_id
"""

SAYISAL_SUTUNLAR = ["kullanim_suresi", "aylik_ucret", "toplam_ucret"]


def veriyi_cek(motor):
    baslangic = time.time()
    veri = pd.read_sql(VERI_SORGUSU, motor)
    sure = time.time() - baslangic
    print(f"Veritabanından {len(veri)} satır çekildi ({sure:.3f} sn)")
    return veri


def on_isleme(veri):
    veri = veri.copy()

    # toplam_ucret bos olanlar kullanim suresi 0 olan yeni musteriler, 0 yaziyoruz
    print("Boş toplam_ucret sayısı:", veri["toplam_ucret"].isna().sum())
    veri["toplam_ucret"] = veri["toplam_ucret"].fillna(0)
    veri["aylik_ucret"] = veri["aylik_ucret"].astype(float)
    veri["toplam_ucret"] = veri["toplam_ucret"].astype(float)

    y = veri["ayrildi_mi"].astype(int)
    X = veri.drop(columns=["musteri_id", "ayrildi_mi"])

    # bool sutunlari 0/1 yap, yazi olanlari one-hot encoding ile cevir
    for sutun in ["yasli_mi", "partneri_var", "bakmakla_yukumlu", "kagitsiz_fatura"]:
        X[sutun] = X[sutun].astype(int)
    X = pd.get_dummies(X, drop_first=True, dtype=int)

    return X, y


def metrikleri_hesapla(y_gercek, y_tahmin):
    return {
        "accuracy": accuracy_score(y_gercek, y_tahmin),
        "precision": precision_score(y_gercek, y_tahmin),
        "recall": recall_score(y_gercek, y_tahmin),
        "f1": f1_score(y_gercek, y_tahmin),
    }


def risk_seviyesi(olasilik):
    if olasilik >= 0.6:
        return "Yüksek"
    elif olasilik >= 0.3:
        return "Orta"
    return "Düşük"


def main():
    motor = baglanti_al()
    veri = veriyi_cek(motor)
    X, y = on_isleme(veri)
    print("Özellik sayısı (one-hot sonrası):", X.shape[1])

    X_egitim, X_test, y_egitim, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # normalizasyon: sayisal sutunlari olcekle (logistic regression icin onemli)
    olcekleyici = StandardScaler()
    X_egitim = X_egitim.copy()
    X_test = X_test.copy()
    X_egitim[SAYISAL_SUTUNLAR] = olcekleyici.fit_transform(X_egitim[SAYISAL_SUTUNLAR])
    X_test[SAYISAL_SUTUNLAR] = olcekleyici.transform(X_test[SAYISAL_SUTUNLAR])

    modeller = {
        "Logistic Regression": LogisticRegression(max_iter=1000),
        "Random Forest": RandomForestClassifier(
            n_estimators=200, max_depth=10, class_weight="balanced", random_state=42
        ),
    }

    sonuclar = {}
    for ad, model in modeller.items():
        model.fit(X_egitim, y_egitim)
        tahmin = model.predict(X_test)
        sonuclar[ad] = metrikleri_hesapla(y_test, tahmin)

        print(f"\n--- {ad} ---")
        for metrik, deger in sonuclar[ad].items():
            print(f"{metrik}: {deger:.4f}")
        print("Karışıklık matrisi (confusion matrix):\n", confusion_matrix(y_test, tahmin))

    # metrikleri veritabanina kaydet
    with motor.begin() as conn:
        for ad, m in sonuclar.items():
            conn.execute(
                text("""INSERT INTO model_sonuclari (model_adi, accuracy, precision_, recall, f1_skor)
                        VALUES (:ad, :acc, :pre, :rec, :f1)"""),
                {"ad": ad, "acc": m["accuracy"], "pre": m["precision"], "rec": m["recall"], "f1": m["f1"]},
            )

    # F1 skoru daha yuksek olan modeli secip tum musteriler icin tahmin yapiyoruz
    secilen_ad = max(sonuclar, key=lambda a: sonuclar[a]["f1"])
    secilen_model = modeller[secilen_ad]
    print(f"\nSeçilen model: {secilen_ad}")

    if secilen_ad == "Random Forest":
        onemler = pd.Series(secilen_model.feature_importances_, index=X.columns)
        print("\nEn önemli 10 özellik:")
        print(onemler.sort_values(ascending=False).head(10).round(4))

    X_hepsi = X.copy()
    X_hepsi[SAYISAL_SUTUNLAR] = olcekleyici.transform(X_hepsi[SAYISAL_SUTUNLAR])
    olasiliklar = secilen_model.predict_proba(X_hepsi)[:, 1]

    tahmin_tablosu = pd.DataFrame({
        "musteri_id": veri["musteri_id"],
        "tahmin": olasiliklar >= 0.5,
        "ayrilma_olasiligi": olasiliklar.round(4),
        "risk_seviyesi": [risk_seviyesi(o) for o in olasiliklar],
        "model_adi": secilen_ad,
    })

    # eski tahminleri silip yenilerini yaziyoruz
    baslangic = time.time()
    with motor.begin() as conn:
        conn.execute(text("DELETE FROM tahminler"))
    tahmin_tablosu.to_sql("tahminler", motor, if_exists="append", index=False)
    print(f"\n{len(tahmin_tablosu)} tahmin veritabanına yazıldı ({time.time() - baslangic:.3f} sn)")
    print(tahmin_tablosu["risk_seviyesi"].value_counts())


if __name__ == "__main__":
    main()
