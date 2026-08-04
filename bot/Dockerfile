FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# پوشه pdfs رو mount میکنیم (توی docker-compose تعریف میشه)
RUN mkdir -p pdfs

CMD ["python", "bot.py"]