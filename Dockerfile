# Етап 1: Встановлення залежностей (він не потрапить у фінальний образ, щоб той був легшим)
FROM python:3.13-slim AS builder
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Етап 2: Фінальний образ
FROM python:3.13-slim
WORKDIR /app

# Копіюємо готове віртуальне середовище з першого етапу
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    DATABASE_PATH=/app/data/database.db

# Створюємо папку для бази даних
RUN mkdir -p /app/data

# Копіюємо код застосунку
COPY . .

# Відкриваємо порт
EXPOSE 5000

# Перевірка працездатності (health check)
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/health')" || exit 1

# Команда запуску
CMD ["python", "app.py"]