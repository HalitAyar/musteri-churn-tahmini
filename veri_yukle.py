# CSV dosyasini bir kere okuyup PostgreSQL'e aktaran script.
# Bundan sonra model veriyi sadece veritabanindan cekiyor.

import pandas as pd
from sqlalchemy import text
from baglanti import baglanti_al

CSV_YOLU = "data/WA_Fn-UseC_-Telco-Customer-Churn.csv"


def evet_hayir(seri):
    # "Yes"/"No" degerlerini True/False yap
    return seri.map({"Yes": True, "No": False})


def tablolari_olustur(motor):
    with open("sql/tablolar.sql", encoding="utf-8") as f:
        sql_kodu = f.read()
    with motor.begin() as conn:
        conn.execute(text(sql_kodu))
    print("Tablolar oluşturuldu.")


def main():
    motor = baglanti_al()
    tablolari_olustur(motor)

    veri = pd.read_csv(CSV_YOLU)
    print("CSV okundu, satır sayısı:", len(veri))

    # TotalCharges sutununda 11 tane bosluk var, sayiya cevirince NaN oluyor
    veri["TotalCharges"] = pd.to_numeric(veri["TotalCharges"], errors="coerce")

    musteriler = pd.DataFrame({
        "musteri_id": veri["customerID"],
        "cinsiyet": veri["gender"],
        "yasli_mi": veri["SeniorCitizen"] == 1,
        "partneri_var": evet_hayir(veri["Partner"]),
        "bakmakla_yukumlu": evet_hayir(veri["Dependents"]),
    })

    abonelikler = pd.DataFrame({
        "musteri_id": veri["customerID"],
        "kullanim_suresi": veri["tenure"],
        "sozlesme_tipi": veri["Contract"],
        "kagitsiz_fatura": evet_hayir(veri["PaperlessBilling"]),
        "odeme_yontemi": veri["PaymentMethod"],
        "aylik_ucret": veri["MonthlyCharges"],
        "toplam_ucret": veri["TotalCharges"],
        "ayrildi_mi": evet_hayir(veri["Churn"]),
    })

    hizmetler = pd.DataFrame({
        "musteri_id": veri["customerID"],
        "telefon_hizmeti": veri["PhoneService"],
        "coklu_hat": veri["MultipleLines"],
        "internet_hizmeti": veri["InternetService"],
        "online_guvenlik": veri["OnlineSecurity"],
        "online_yedekleme": veri["OnlineBackup"],
        "cihaz_koruma": veri["DeviceProtection"],
        "teknik_destek": veri["TechSupport"],
        "tv_yayini": veri["StreamingTV"],
        "film_yayini": veri["StreamingMovies"],
    })

    # once musteriler, cunku diger tablolar ona foreign key ile bagli
    musteriler.to_sql("musteriler", motor, if_exists="append", index=False)
    abonelikler.to_sql("abonelikler", motor, if_exists="append", index=False)
    hizmetler.to_sql("hizmetler", motor, if_exists="append", index=False)

    with motor.connect() as conn:
        for tablo in ["musteriler", "abonelikler", "hizmetler"]:
            sayi = conn.execute(text(f"SELECT COUNT(*) FROM {tablo}")).scalar()
            print(f"{tablo}: {sayi} kayıt")


if __name__ == "__main__":
    main()
