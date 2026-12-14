-- Musteri churn projesi tablo yapisi
-- CSV'deki tek buyuk tablo 3 tabloya bolundu (musteri bilgisi / abonelik / hizmetler)
-- tahminler ve model_sonuclari tablolari modelin ciktilarini tutmak icin

DROP TABLE IF EXISTS tahminler;
DROP TABLE IF EXISTS model_sonuclari;
DROP TABLE IF EXISTS hizmetler;
DROP TABLE IF EXISTS abonelikler;
DROP TABLE IF EXISTS musteriler;

CREATE TABLE musteriler (
    musteri_id        VARCHAR(20) PRIMARY KEY,  -- veri setindeki orijinal kod (7590-VHVEG gibi)
    musteri_no        SERIAL UNIQUE,            -- arayuzde kullanmak icin 1, 2, 3 ... diye giden numara
    cinsiyet          VARCHAR(10) NOT NULL,
    yasli_mi          BOOLEAN NOT NULL,
    partneri_var      BOOLEAN NOT NULL,
    bakmakla_yukumlu  BOOLEAN NOT NULL
);

CREATE TABLE abonelikler (
    musteri_id       VARCHAR(20) PRIMARY KEY REFERENCES musteriler(musteri_id),
    kullanim_suresi  INTEGER NOT NULL,          -- ay cinsinden
    sozlesme_tipi    VARCHAR(20) NOT NULL,
    kagitsiz_fatura  BOOLEAN NOT NULL,
    odeme_yontemi    VARCHAR(40) NOT NULL,
    aylik_ucret      NUMERIC(8,2) NOT NULL,
    toplam_ucret     NUMERIC(10,2),             -- yeni musterilerde bos olabiliyor
    ayrildi_mi       BOOLEAN NOT NULL           -- hedef degisken (Churn)
);

CREATE TABLE hizmetler (
    musteri_id        VARCHAR(20) PRIMARY KEY REFERENCES musteriler(musteri_id),
    telefon_hizmeti   VARCHAR(20),
    coklu_hat         VARCHAR(20),
    internet_hizmeti  VARCHAR(20),
    online_guvenlik   VARCHAR(20),
    online_yedekleme  VARCHAR(20),
    cihaz_koruma      VARCHAR(20),
    teknik_destek     VARCHAR(20),
    tv_yayini         VARCHAR(20),
    film_yayini       VARCHAR(20)
);

CREATE TABLE tahminler (
    tahmin_id          SERIAL PRIMARY KEY,
    musteri_id         VARCHAR(20) REFERENCES musteriler(musteri_id),
    tahmin             BOOLEAN,                 -- true = ayrilacak
    ayrilma_olasiligi  NUMERIC(5,4),
    risk_seviyesi      VARCHAR(10),             -- Düşük / Orta / Yüksek
    model_adi          VARCHAR(50),
    tahmin_tarihi      TIMESTAMP DEFAULT NOW()
);

CREATE TABLE model_sonuclari (
    sonuc_id       SERIAL PRIMARY KEY,
    model_adi      VARCHAR(50),
    accuracy       NUMERIC(5,4),
    precision_     NUMERIC(5,4),
    recall         NUMERIC(5,4),
    f1_skor        NUMERIC(5,4),
    egitim_tarihi  TIMESTAMP DEFAULT NOW()
);

-- arayuzde en cok bu alanlarla arama/filtreleme yapiliyor
CREATE INDEX idx_tahmin_musteri ON tahminler(musteri_id);
CREATE INDEX idx_tahmin_risk ON tahminler(risk_seviyesi);
CREATE INDEX idx_abonelik_sozlesme ON abonelikler(sozlesme_tipi);
