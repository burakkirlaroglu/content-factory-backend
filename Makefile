COMPOSE_LOCAL = docker compose \
	--env-file .env.local \
	-f docker/compose/base.yml \
	-f docker/compose/postgres.yml \
	-f docker/compose/redis.yml \
	-f docker/compose/minio.yml \
	-f docker/compose/minio-init.yml \
	-f docker/compose/django.yml \
	-f docker/compose/workers.yml \
	-f docker/compose/local.yml

COMPOSE_PROD = docker compose \
	--env-file .env.prod \
	-f docker/compose/base.yml \
	-f docker/compose/postgres.yml \
	-f docker/compose/redis.yml \
	-f docker/compose/minio.yml \
	-f docker/compose/minio-init.yml \
	-f docker/compose/django.yml \
	-f docker/compose/workers.yml \
	-f docker/compose/nginx.yml \
	-f docker/compose/prod.yml

DOMAIN ?= app.prodpodcast.com
LOCAL_IP ?= 127.0.0.1


# ---------------------------------------------------------------------
# Local development
# ---------------------------------------------------------------------

.PHONY: up
up:
	$(COMPOSE_LOCAL) up --build

.PHONY: up-d
up-d:
	$(COMPOSE_LOCAL) up -d --build

.PHONY: down
down:
	$(COMPOSE_LOCAL) down

.PHONY: logs
logs:
	$(COMPOSE_LOCAL) logs -f

.PHONY: ps
ps:
	$(COMPOSE_LOCAL) ps

.PHONY: config
config:
	$(COMPOSE_LOCAL) config

.PHONY: test
test:
	$(COMPOSE_LOCAL) exec -T web pytest -q

.PHONY: check
check:
	$(COMPOSE_LOCAL) exec -T web python manage.py check

.PHONY: shell
shell:
	$(COMPOSE_LOCAL) exec web python manage.py shell

.PHONY: web-shell
web-shell:
	$(COMPOSE_LOCAL) exec web bash

.PHONY: local-storage-smoke
local-storage-smoke:
	$(COMPOSE_LOCAL) exec -T web python manage.py storage_smoke_test

.PHONY: local-health
local-health:
	curl -fsS http://localhost:8000/api/health/


# ---------------------------------------------------------------------
# Production-like runtime
# ---------------------------------------------------------------------

.PHONY: prod-config
prod-config:
	$(COMPOSE_PROD) config

.PHONY: prod-build
prod-build:
	$(COMPOSE_PROD) build

.PHONY: prod-up
prod-up:
	$(COMPOSE_PROD) up --build

.PHONY: prod-up-d
prod-up-d:
	$(COMPOSE_PROD) up -d --build

.PHONY: prod-down
prod-down:
	$(COMPOSE_PROD) down

.PHONY: prod-restart
prod-restart:
	$(COMPOSE_PROD) restart

.PHONY: prod-logs
prod-logs:
	$(COMPOSE_PROD) logs -f

.PHONY: prod-ps
prod-ps:
	$(COMPOSE_PROD) ps

.PHONY: prod-web-shell
prod-web-shell:
	$(COMPOSE_PROD) exec web bash

.PHONY: prod-shell
prod-shell:
	$(COMPOSE_PROD) exec web python manage.py shell

.PHONY: prod-check
prod-check:
	$(COMPOSE_PROD) exec -T web python manage.py check --deploy

.PHONY: prod-migrations
prod-migrations:
	$(COMPOSE_PROD) exec -T web python manage.py makemigrations

.PHONY: prod-migrate
prod-migrate:
	$(COMPOSE_PROD) exec -T web python manage.py migrate

.PHONY: prod-migrate-run
prod-migrate-run:
	$(COMPOSE_PROD) run --rm web python manage.py migrate

.PHONY: prod-collectstatic
prod-collectstatic:
	$(COMPOSE_PROD) exec -T web python manage.py collectstatic --noinput

.PHONY: prod-collectstatic-run
prod-collectstatic-run:
	$(COMPOSE_PROD) run --rm web python manage.py collectstatic --noinput

.PHONY: prod-createsuperuser
prod-createsuperuser:
	$(COMPOSE_PROD) exec web python manage.py createsuperuser

.PHONY: prod-storage-smoke
prod-storage-smoke:
	$(COMPOSE_PROD) exec -T web python manage.py storage_smoke_test

.PHONY: prod-nginx-test
prod-nginx-test:
	$(COMPOSE_PROD) exec -T nginx nginx -t

.PHONY: prod-health
prod-health:
	@echo "Checking nginx health through production domain routing..."
	curl -fsS --resolve $(DOMAIN):80:$(LOCAL_IP) http://$(DOMAIN)/nginx-health
	@echo "Checking backend health through production HTTPS routing..."
	curl -fsS --resolve $(DOMAIN):443:$(LOCAL_IP) https://$(DOMAIN)/api/health/
	@echo "Production health check passed."

.PHONY: prod-env-check
prod-env-check:
	@test -f .env.prod || (echo "ERROR: .env.prod file is missing." && exit 1)
	@echo ".env.prod exists."

# ---------------------------------------------------------------------
# Production database backup
# ---------------------------------------------------------------------

.PHONY: prod-backup-postgres
prod-backup-postgres:
	./deploy/scripts/backup_postgres.sh

.PHONY: prod-list-postgres-backups
prod-list-postgres-backups:
	ls -lah backups/postgres | tail -n 10


# ---------------------------------------------------------------------
# Logs by service
# ---------------------------------------------------------------------

.PHONY: prod-logs-web
prod-logs-web:
	$(COMPOSE_PROD) logs -f web

.PHONY: prod-logs-nginx
prod-logs-nginx:
	$(COMPOSE_PROD) logs -f nginx

.PHONY: prod-logs-default
prod-logs-default:
	$(COMPOSE_PROD) logs -f celery-default

.PHONY: prod-logs-llm
prod-logs-llm:
	$(COMPOSE_PROD) logs -f celery-llm

.PHONY: prod-logs-audio
prod-logs-audio:
	$(COMPOSE_PROD) logs -f celery-audio

.PHONY: prod-logs-video
prod-logs-video:
	$(COMPOSE_PROD) logs -f celery-video

.PHONY: prod-logs-minio
prod-logs-minio:
	$(COMPOSE_PROD) logs -f minio


# ---------------------------------------------------------------------
# Useful one-shot production smoke flow
# ---------------------------------------------------------------------

.PHONY: prod-smoke
prod-smoke:
	$(COMPOSE_PROD) ps
	curl -fsS http://localhost/nginx-health
	curl -fsS http://localhost/api/health/
	$(COMPOSE_PROD) exec -T nginx nginx -t
	$(COMPOSE_PROD) exec -T web python manage.py check --deploy
	$(COMPOSE_PROD) exec -T web python manage.py storage_smoke_test


.PHONY: prod-test-telegram
prod-test-telegram:
	$(COMPOSE_PROD) exec -T web python manage.py send_test_telegram_notification