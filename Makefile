COMPOSE ?= docker compose

.PHONY: up logs down reset psql status check

up:
	DOCKER_BUILDKIT=0 $(COMPOSE) up -d --build

logs:
	$(COMPOSE) logs -f db

status:
	$(COMPOSE) ps

down:
	$(COMPOSE) down

reset:
	$(COMPOSE) down -v

psql:
	docker exec -it learning_sql_db psql -U shop -d shop

check:
	python3 -c "import sys; sys.path.insert(0,'lab'); from app.course import tasks; issues = tasks.validate(); print('\n'.join(issues)); raise SystemExit(1 if issues else 0)"
