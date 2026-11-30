COMPOSE ?= $(shell docker compose version >/dev/null 2>&1 && echo "docker compose" || echo docker-compose)

.PHONY: up up-whatsapp down build logs seed seed-light test test-pg test-domain web-build shell daily-reports smoke

up:            ## sobe db + api + web
	$(COMPOSE) up -d --build

up-whatsapp:   ## sobe também Evolution API, Redis e banco isolado para a demo
	$(COMPOSE) -f docker-compose.yml -f docker-compose.whatsapp.yml up -d --build

down:
	$(COMPOSE) -f docker-compose.yml -f docker-compose.whatsapp.yml down

build:
	$(COMPOSE) build

logs:
	$(COMPOSE) logs -f api web

seed:          ## recria o banco com o seed completo (inclui histórico simulado)
	$(COMPOSE) run --rm api python -m app.seed --reset

seed-light:    ## recria o banco só com grafo, conteúdo e contas (sem histórico)
	$(COMPOSE) run --rm api python -m app.seed --reset --sem-historico

test:          ## todos os testes do backend (unit + integração)
	$(COMPOSE) run --rm --no-deps api pytest -q

test-pg:       ## mesma suíte contra o Postgres (pega diferenças que o SQLite não pega)
	$(COMPOSE) up -d db
	$(COMPOSE) exec -T db sh -c 'createdb -U $${POSTGRES_USER:-bncc} bncc_test 2>/dev/null || true'
	$(COMPOSE) run --rm -e TEST_DATABASE_URL=postgresql+psycopg://bncc:bncc@db:5432/bncc_test api pytest -q

test-domain:   ## só os testes das regras de domínio
	$(COMPOSE) run --rm --no-deps api pytest -q tests/unit

web-build:     ## typecheck + build do front
	$(COMPOSE) run --rm --no-deps web sh -c "npm install --no-audit --no-fund && npm run build"

daily-reports: ## lote diário do redator (agendável em cron)
	$(COMPOSE) run --rm api python -m app.jobs.daily_reports

smoke:         ## fluxo ponta a ponta contra a API no ar (rode `make up` antes)
	$(COMPOSE) run --rm -e SMOKE_BASE=http://api:8000 api python scripts/smoke.py

shell:
	$(COMPOSE) run --rm api bash
