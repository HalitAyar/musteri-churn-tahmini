# Müşteri Kaybı (Churn) Tahmini - Veritabanı ve Makine Öğrenmesi Entegrasyonu

Telco Customer Churn veri seti PostgreSQL'e aktarılıyor, model veriyi doğrudan veritabanından
SQL ile çekiyor, tahminler tekrar veritabanına yazılıyor ve Streamlit arayüzünde gösteriliyor.

## Kullanılanlar
- Python 3.10+
- PostgreSQL 16 (Docker)
- pandas, scikit-learn, SQLAlchemy, psycopg2, Streamlit

## Dosyalar
| Dosya | Ne yapıyor |
|---|---|
| docker-compose.yml | PostgreSQL ve uygulama konteynerlerini başlatır |
| Dockerfile | Python uygulamasının imajı |
| sql/tablolar.sql | Tabloları ve indeksleri oluşturur |
| baglanti.py | Veritabanı bağlantı bilgileri |
| veri_yukle.py | CSV'yi bir kere okuyup tablolara aktarır |
| model_egit.py | Veriyi DB'den çeker, ön işleme, model eğitimi, metrikler, tahminleri DB'ye yazar |
| arayuz.py | Sonuçları veritabanından okuyup gösterir |

## Çalıştırma (Docker)
```
docker compose up --build
```
Bu komut sırasıyla:
1. PostgreSQL konteynerini başlatır ve hazır olmasını bekler (healthcheck)
2. `veri_yukle.py` ile CSV'yi tablolara aktarır
3. `model_egit.py` ile modeli eğitir, metrikleri ve tahminleri veritabanına yazar
4. Arayüzü açar: http://localhost:8501

Durdurmak için: `docker compose down` (verileri de silmek için: `docker compose down -v`)

## Sunumda sıfırdan ayağa kaldırma
```
docker compose down -v
docker compose up --build
```
`down -v` eski konteynerleri ve veritabanını siler. `up --build` her şeyi baştan kurar: tablolar oluşturulur, veri yüklenir, model eğitilir, arayüz açılır.

## Docker olmadan (geliştirme için)
```
docker compose up -d postgres
pip install -r requirements.txt
python veri_yukle.py
python model_egit.py
streamlit run arayuz.py
```
Veri seti: https://www.kaggle.com/datasets/blastchar/telco-customer-churn (data/ klasöründe)
