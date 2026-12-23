# Ambiente Docker para Render com as bibliotecas nativas exigidas pelo WeasyPrint.
# O projeto usa o arquivo "requeriments.txt" (grafia existente no repositório).
FROM python:3.13-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Bibliotecas de execução do WeasyPrint (Pango, HarfBuzz e GDK-PixBuf),
# além de fontes e MIME types para renderização consistente.
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpango-1.0-0 \
    libpangoft2-1.0-0 \
    libharfbuzz0b \
    libharfbuzz-subset0 \
    libgdk-pixbuf-2.0-0 \
    shared-mime-info \
    fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

COPY requeriments.txt ./requeriments.txt
RUN python -m pip install --upgrade pip && \
    python -m pip install -r requeriments.txt

COPY . .

EXPOSE 10000

# O Render fornece PORT automaticamente; 10000 é o fallback local.
CMD ["sh", "-c", "gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-10000}"]
