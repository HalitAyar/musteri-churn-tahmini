# Model sonuçlarını veritabanından okuyup gösteren arayüz


import pandas as pd
import streamlit as st
from baglanti import baglanti_al

st.set_page_config(page_title="Müşteri Kaybı Tahmini", layout="centered")

# veri setindeki ingilizce değerlerin Türkce karşılıkları
CEVIRI = {
    "Month-to-month": "Aylık",
    "One year": "1 Yıllık",
    "Two year": "2 Yıllık",
    "Fiber optic": "Fiber optik",
    "DSL": "DSL",
    "No": "Yok",
}


def cevir(deger):
    return CEVIRI.get(deger, deger)


def yuzde(oran):
    # 0.758 -> %75,8 (Türkçede ondalık ayracı virgül)
    return f"%{oran * 100:.1f}".replace(".", ",")


motor = baglanti_al()

st.title("Müşteri Kaybı Tahmin Sistemi")
st.caption("Veriler ve tahminler PostgreSQL veritabanından okunmaktadır.")

# ---------------- 1) Model sonucu ----------------
st.subheader("Model Performansı")

sonuclar = pd.read_sql(
    """SELECT DISTINCT ON (model_adi) model_adi, accuracy, precision_, recall, f1_skor
       FROM model_sonuclari ORDER BY model_adi, egitim_tarihi DESC""",
    motor,
)
kullanilan_model = pd.read_sql("SELECT model_adi FROM tahminler LIMIT 1", motor)["model_adi"][0]
secilen = sonuclar[sonuclar["model_adi"] == kullanilan_model].iloc[0]

st.write(f"Kullanılan model: **{kullanilan_model}**")
k1, k2, k3, k4 = st.columns(4)
k1.metric("Doğruluk", yuzde(float(secilen["accuracy"])))
k2.metric("Kesinlik", yuzde(float(secilen["precision_"])))
k3.metric("Duyarlılık", yuzde(float(secilen["recall"])))
k4.metric("F1 Skoru", f"{float(secilen['f1_skor']):.3f}".replace(".", ","))

with st.expander("Diğer modelle karşılaştırma"):
    tablo = pd.DataFrame({
        "Model": sonuclar["model_adi"],
        "Doğruluk": sonuclar["accuracy"].astype(float).map(yuzde),
        "Duyarlılık": sonuclar["recall"].astype(float).map(yuzde),
        "F1 Skoru": sonuclar["f1_skor"].astype(float).map(lambda x: f"{x:.3f}".replace(".", ",")),
    })
    st.dataframe(tablo, hide_index=True, use_container_width=True)

# ---------------- 2) Risk ozeti ----------------
st.subheader("Risk Özeti")

dagilim = pd.read_sql(
    "SELECT risk_seviyesi, COUNT(*) AS sayi FROM tahminler GROUP BY risk_seviyesi",
    motor,
).set_index("risk_seviyesi")["sayi"]

r1, r2, r3 = st.columns(3)
r1.metric("Düşük riskli müşteri", int(dagilim.get("Düşük", 0)))
r2.metric("Orta riskli müşteri", int(dagilim.get("Orta", 0)))
r3.metric("Yüksek riskli müşteri", int(dagilim.get("Yüksek", 0)))

# ---------------- 3) En riskli musteriler ----------------
st.subheader("En Riskli 10 Müşteri")

riskliler = pd.read_sql(
    """SELECT m.musteri_no, t.ayrilma_olasiligi, a.sozlesme_tipi, a.kullanim_suresi
       FROM tahminler t
       JOIN musteriler m ON t.musteri_id = m.musteri_id
       JOIN abonelikler a ON t.musteri_id = a.musteri_id
       ORDER BY t.ayrilma_olasiligi DESC LIMIT 10""",
    motor,
)
riskliler["ayrilma_olasiligi"] = riskliler["ayrilma_olasiligi"].astype(float).map(yuzde)
riskliler["sozlesme_tipi"] = riskliler["sozlesme_tipi"].map(cevir)
riskliler.columns = ["Müşteri No", "Ayrılma Olasılığı", "Sözleşme", "Abonelik Süresi (ay)"]
st.dataframe(riskliler, hide_index=True, use_container_width=True)

# ---------------- 4) Musteri sorgulama ----------------
st.subheader("Müşteri Sorgula")

en_buyuk_no = int(pd.read_sql("SELECT MAX(musteri_no) AS n FROM musteriler", motor)["n"][0])
musteri_no = st.number_input(
    f"Müşteri numarası (1 - {en_buyuk_no})", min_value=1, max_value=en_buyuk_no, value=1, step=1
)

musteri = pd.read_sql(
    """SELECT a.kullanim_suresi, a.sozlesme_tipi, a.aylik_ucret, a.ayrildi_mi,
              h.internet_hizmeti, t.tahmin, t.ayrilma_olasiligi, t.risk_seviyesi
       FROM musteriler m
       JOIN abonelikler a ON m.musteri_id = a.musteri_id
       JOIN hizmetler h ON m.musteri_id = h.musteri_id
       LEFT JOIN tahminler t ON m.musteri_id = t.musteri_id
       WHERE m.musteri_no = %(no)s""",
    motor,
    params={"no": int(musteri_no)},
)

if musteri.empty:
    st.warning("Bu numaraya ait müşteri bulunamadı.")
else:
    m = musteri.iloc[0]

    s1, s2, s3 = st.columns(3)
    s1.metric("Ayrılma Olasılığı", yuzde(float(m["ayrilma_olasiligi"])))
    s2.metric("Risk Seviyesi", m["risk_seviyesi"])
    s3.metric("Gerçek Durum", "Ayrıldı" if m["ayrildi_mi"] else "Devam ediyor")

    if bool(m["tahmin"]) == bool(m["ayrildi_mi"]):
        st.success("Modelin tahmini bu müşteri için doğru.")
    else:
        st.error("Modelin tahmini bu müşteri için yanlış.")

    # modelin en onemli buldugu 4 ozellik
    st.write("Tahmini en çok etkileyen bilgiler:")
    bilgiler = pd.DataFrame({
        "Bilgi": ["Abonelik Süresi", "Sözleşme Tipi", "Aylık Ücret", "İnternet Hizmeti"],
        "Değer": [
            f"{m['kullanim_suresi']} ay",
            cevir(m["sozlesme_tipi"]),
            f"{float(m['aylik_ucret']):.2f} $".replace(".", ","),
            cevir(m["internet_hizmeti"]),
        ],
    })
    st.dataframe(bilgiler, hide_index=True, use_container_width=True)
