COMPOSE_LOCAL = docker compose \
	-f docker/compose/base.yml \
	-f docker/compose/postgres.yml \
	-f docker/compose/redis.yml \
	-f docker/compose/minio.yml \
	-f docker/compose/minio-init.yml \
	-f docker/compose/django.yml \
	-f docker/compose/workers.yml \
	-f docker/compose/local.yml

COMPOSE_PROD = docker compose \
	-f docker/compose/base.yml \
	-f docker/compose/postgres.yml \
	-f docker/compose/redis.yml \
	-f docker/compose/minio.yml \
	-f docker/compose/minio-init.yml \
	-f docker/compose/django.yml \
	-f docker/compose/workers.yml \
	-f docker/compose/nginx.yml \
	-f docker/compose/prod.yml

up:
	$(COMPOSE_LOCAL) up --build

up-d:
	$(COMPOSE_LOCAL) up -d --build

down:
	$(COMPOSE_LOCAL) down

logs:
	$(COMPOSE_LOCAL) logs -f

test:
	$(COMPOSE_LOCAL) exec web pytest -q

check:
	$(COMPOSE_LOCAL) exec web python manage.py check

shell:
	$(COMPOSE_LOCAL) exec web python manage.py shell

prod-up:
	$(COMPOSE_PROD) --env-file .env.prod up -d --build

prod-down:
	$(COMPOSE_PROD) --env-file .env.prod down

prod-logs:
	$(COMPOSE_PROD) --env-file .env.prod logs -f

prod-migrate:
	$(COMPOSE_PROD) --env-file .env.prod exec web python manage.py migrate

prod-collectstatic:
	$(COMPOSE_PROD) --env-file .env.prod exec web python manage.py collectstatic --noinput

prod-check:
	$(COMPOSE_PROD) --env-file .env.prod exec web python manage.py check

prod-createsuperuser:
	$(COMPOSE_PROD) --env-file .env.prod exec web python manage.py createsuperuser

prod-shell:
	$(COMPOSE_PROD) --env-file .env.prod exec web python manage.py shell

prod-migrate-run:
	$(COMPOSE_PROD) --env-file .env.prod run --rm web python manage.py migrate

prod-collectstatic-run:
	$(COMPOSE_PROD) --env-file .env.prod run --rm web python manage.py collectstatic --noinput

prod-config:
	$(COMPOSE_PROD) config

prod-exec-web:
	$(COMPOSE_PROD) exec web python manage.py check --deploy