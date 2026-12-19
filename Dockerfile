FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /srv

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY static ./static

# Exécution sans privilèges root
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000
# $PORT est fourni par la plupart des hébergeurs (Render, Railway, Fly...) ; 8000 par défaut.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
