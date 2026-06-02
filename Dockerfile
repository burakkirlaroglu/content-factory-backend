FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1

ARG APP_USER=appuser
ARG APP_UID=10001
ARG APP_GID=10001

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    ffmpeg \
    curl \
    netcat-openbsd \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt

RUN pip install --upgrade pip \
    && pip install -r /app/requirements.txt

RUN groupadd --gid ${APP_GID} ${APP_USER} \
    && useradd \
        --uid ${APP_UID} \
        --gid ${APP_GID} \
        --shell /usr/sbin/nologin \
        --create-home \
        ${APP_USER}

COPY . /app/

RUN mkdir -p \
        /app/staticfiles \
        /app/media \
        /app/logs \
        /tmp/content-factory \
    && chown -R root:root /app \
    && chown -R ${APP_UID}:${APP_GID} \
        /app/staticfiles \
        /app/media \
        /app/logs \
        /tmp/content-factory

USER ${APP_UID}:${APP_GID}

EXPOSE 8000

CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000"]