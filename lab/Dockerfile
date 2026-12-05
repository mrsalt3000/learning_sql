FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Jinja2 лежит локальным wheelhouse: на этой машине BuildKit без сети,
# а пакет нужен порталу. Обычная установка из PyPI тоже работает.
COPY vendor ./vendor
RUN pip install --no-cache-dir --no-index --find-links=/app/vendor \
    jinja2==3.1.6 markupsafe==3.0.3

COPY app ./app
COPY static ./static
COPY templates ./templates

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
