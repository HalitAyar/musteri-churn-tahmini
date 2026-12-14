FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8501

# once veri DB'ye yükleniyor, sonra model eğitiliyor, en son arayuz açılıyor
CMD ["sh", "-c", "python veri_yukle.py && python model_egit.py && streamlit run arayuz.py --server.address=0.0.0.0 --server.port=8501 --browser.gatherUsageStats=false"]
