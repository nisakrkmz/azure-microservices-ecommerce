# Kucuk ve resmi bir Python imajindan basliyoruz
FROM python:3.12-slim

# Calisma dizini
WORKDIR /app

# Once sadece requirements'i kopyalayip kuruyoruz (Docker cache avantaji)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Uygulama kodunu kopyala
COPY main.py .

# Guvenlik: root yerine normal bir kullanici olustur ve ona gec
RUN useradd --create-home appuser
USER appuser

# Container 8000 portunu dinleyecek
EXPOSE 8000

# Uygulamayi baslat
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
