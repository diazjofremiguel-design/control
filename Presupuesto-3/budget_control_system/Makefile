.PHONY: deploy up down reset logs build test seed ingest run

deploy:        ## Despliegue rápido: construir y levantar en segundo plano
	./deploy.sh up

up:            ## Levantar el stack (primer plano, útil para depurar)
	docker compose up --build

down:          ## Parar y eliminar contenedores
	docker compose down

reset:         ## Parar y BORRAR también el volumen de datos de PostgreSQL
	docker compose down -v

logs:          ## Seguir los logs de la API
	docker compose logs -f api

build:         ## Solo construir la imagen
	docker compose build

test:          ## Ejecutar la batería de tests
	PYTHONPATH=src pytest -q

seed:          ## Cargar datos de demostración (SQLite local)
	PYTHONPATH=src python scripts/seed_demo.py

ingest:        ## Ingerir la matriz de data/ (SQLite local). Uso: make ingest FILE=data/archivo.xlsx
	PYTHONPATH=src python scripts/ingest_matrix.py $(FILE)

run:           ## Arrancar la API en local con recarga (SQLite)
	uvicorn app.main:app --reload --app-dir src
