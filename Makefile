.PHONY: up down logs test init

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f

test:
	docker compose exec analyzer pytest

init:
	mkdir -p src config sql tests docker docs
	touch .env
