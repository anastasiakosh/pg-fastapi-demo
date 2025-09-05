APP?=pg-fastapi-demo

.PHONY: up down logs ps build reset psql curl demo

build:
	docker compose build --no-cache

up:
	docker compose up -d --build

logs:
	docker compose logs -f

ps:
	docker compose ps

down:
	docker compose down

reset:
	docker compose down -v
	docker volume prune -f

psql:
	docker compose exec db psql -U $$POSTGRES_USER -d $$POSTGRES_DB

curl:
	curl -s http://localhost:8000/health | jq . || true
	# get seeded user (id=1)
	curl -s http://localhost:8000/users/1 | jq . || true

demo:
	echo "Create user"; \
	curl -s -X POST http://localhost:8000/users \
	  -H 'Content-Type: application/json' \
	  -d '{"name":"Alice","email":"alice@example.com"}' | jq .; \
	echo "Deposit"; \
	curl -s -X POST http://localhost:8000/users/2/deposit \
	  -H 'Content-Type: application/json' \
	  -d '{"amount": 50.25}' | jq .; \
	echo "Get user"; \
	curl -s http://localhost:8000/users/2 | jq .
