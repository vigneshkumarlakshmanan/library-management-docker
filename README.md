# PageTurn Library Management — Docker 3-Tier Project

## Architecture
- Nginx: frontend web server and reverse proxy (`localhost:8080`)
- Python Flask + Gunicorn: REST API (internal port 5000)
- MySQL 8.4: persistent relational database (internal port 3306)

## Requirements
- Docker Engine
- Docker Compose plugin (`docker compose version`)

## Start the application
From this project directory:

```bash
docker compose config
docker compose up -d --build
docker compose ps
```

Open **http://localhost:8080**

## Useful commands

```bash
# Follow all logs
docker compose logs -f

# Backend logs
docker compose logs -f backend

# MySQL logs
docker compose logs -f database

# Check API through Nginx
curl http://localhost:8080/api/health

# Stop containers (keeps database volume)
docker compose down

# Stop and DELETE database data (destructive!)
docker compose down -v
```

## API endpoints
- `GET /api/health` — API/database health
- `GET /api/dashboard` — dashboard counts
- `GET /api/books` — list books
- `GET /api/books?search=clean` — search books
- `POST /api/books` — add a book (JSON)
- `PUT /api/books/1` — update a book (JSON)
- `DELETE /api/books/1` — delete a book (only when no copies are issued)
- `POST /api/books/1/issue` — issue a book (JSON: `{"borrower":"Alex"}`)
- `GET /api/loans` — list issue/return activity
- `POST /api/loans/1/return` — return a loan

## Example API request

```bash
curl -X POST http://localhost:8080/api/books \
  -H "Content-Type: application/json" \
  -d '{"title":"Docker Deep Dive","author":"Nigel Poulton","isbn":"9781521822807","category":"Technology","total_copies":2}'
```

## Project structure

```text
library-management-docker/
├── compose.yaml
├── nginx/
│   └── default.conf
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app.py
└── database/
    └── init.sql
```

## Important notes
- MySQL data is stored in the named Docker volume `mysql_data`.
- `database/init.sql` runs only when MySQL initializes an empty data directory. To re-run it from scratch, `docker compose down -v` removes all database data.
- The database is not published to the host; only Nginx is exposed.
- Change the example database passwords before using this beyond a local lab.
- This is a learning/demo application. Add authentication, authorization, CSRF protection, backups, secrets management, input-rate limits and HTTPS before production use.
- Resource limits in `compose.yaml` use Docker Compose service-level `cpus` and `mem_limit`. They are not Swarm deploy reservations.
