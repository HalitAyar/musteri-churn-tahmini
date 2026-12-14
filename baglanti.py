import os
from sqlalchemy import create_engine

# Docker icinde calisirken DB_HOST=postgres, DB_PORT=5432 geliyor (docker-compose.yml)
# PyCharm'dan direkt calistirinca localhost:5433 kullaniliyor
KULLANICI = "churn_user"
SIFRE = "churn_pass"
HOST = os.getenv("DB_HOST", "localhost")
PORT = os.getenv("DB_PORT", "5433")
VERITABANI = "churn_db"


def baglanti_al():
    adres = f"postgresql+psycopg2://{KULLANICI}:{SIFRE}@{HOST}:{PORT}/{VERITABANI}"
    return create_engine(adres)
