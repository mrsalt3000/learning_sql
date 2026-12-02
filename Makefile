COMPOSE ?= docker compose

.PHONY: up logs down reset psql status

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
