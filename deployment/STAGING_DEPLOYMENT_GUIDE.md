# Running the system with Docker Compose

Two ways to run the same images:

| | Staging (S4-01) | Local development |
|---|---|---|
| Files | `docker-compose.yml` | `docker-compose.yml` + `docker-compose.development.yml` |
| Address | `https://{tenant_slug}.<PLATFORM_DOMAIN>` and `https://<PLATFORM_DOMAIN>` | `http://localhost:8080` |
| HTTPS | nginx, one wildcard certificate placed on the server | none |
| Email | a real SMTP server (`SMTP_*` in `.env`) | Mailpit: `http://localhost:8025` |

Services: `postgres` (pgvector/pgvector:pg16), `rabbitmq`, `database-setup` (runs once at each start:
migrations, then the demo organizations of `demo_tenants.yaml` that do not exist yet), `core-service`
(the API), `ai-result-consumer`, `email-relay`, `overdue-analysis-recovery` (FR-13, every 5 minutes),
`ai-microservice`, and `web-application` (nginx: the app, and `/api` passed to `core-service`).
Only nginx publishes ports. The data stays in four volumes: `postgres-data`, `rabbitmq-data`,
`tenant-files` (attachments and logos), `classifier-models` (the tenants' classifier layers).

## Local development

Needs Docker Desktop (Docker Compose 2.24 or newer). From `deployment/`:

```
copy environment.example.env .env          (Linux/macOS: cp environment.example.env .env)
docker compose -f docker-compose.yml -f docker-compose.development.yml up --build
```

The example values work as they are in development. Then:

- `http://localhost:8080`: log in as `customer@north-telecom.test` / `demo-password-1` (the login
  page asks for the organization: `north-telecom`). The other demo accounts are in the README.
- `http://localhost:8025`: every email the system sends.
- `http://localhost:8080/platform/setup`: create the super admin once (there is no demo one).

## Staging, the first time

1. **A server** with Docker Engine and Docker Compose 2.24 or newer, ports 80 and 443 open.
2. **DNS:** two records to the server: `<PLATFORM_DOMAIN>` and `*.<PLATFORM_DOMAIN>`.
   `PLATFORM_DOMAIN` is a domain of two labels, such as `example.com`: the app reads the
   organization from the first label of a three-label address (`north-telecom.example.com`).
3. **Certificate:** one certificate valid for both names (`example.com` and `*.example.com`).
   Put `fullchain.pem` and `privkey.pem` in `deployment/certificates/` (or set
   `TLS_CERTIFICATE_DIRECTORY`). The folder is mounted read-only and is never in an image or in git.
4. **Settings:** copy `environment.example.env` to `.env` and change every value marked CHANGE.
   The passwords go into connection addresses: use letters and digits only.
   SMTP: port 587, STARTTLS when the server offers it (implicit TLS on port 465 is not supported).
5. **Start**, from `deployment/`:

   ```
   docker compose up -d --build
   docker compose ps -a       # database-setup "Exited (0)", every other service "Up" (some "healthy")
   ```

6. Open `https://<PLATFORM_DOMAIN>/platform/setup` and create the super admin.

The demo organizations of `demo_tenants.yaml` are created with their demo passwords. On a server
that others can reach, change those passwords after the first start, or empty `demo_tenants.yaml`
before it.

## Daily operations

| Task | Command (from `deployment/`) |
|---|---|
| Logs of one service | `docker compose logs -f core-service` |
| Update to new code | `git pull`, then `docker compose up -d --build` (`database-setup` migrates every database first) |
| New certificate | replace the two files, then `docker compose exec web-application nginx -s reload` |
| Stop | `docker compose down` (the volumes stay; `down -v` deletes every database and file) |
| Back up the databases | `docker compose exec postgres pg_dumpall -U complaints > backup.sql` |
| Missing embeddings (FR-35) | `docker compose run --rm core-service python -m core_service.complaint_text_embedding_request_entrypoint` |
| Sentiment analysis (optional) | put a Google Cloud Natural Language key in `SENTIMENT_PROVIDER_API_KEY` in `.env`, then `docker compose up -d ai-microservice` (empty: off) |
| First update to the two queues | once: `docker compose up -d rabbitmq`, then `docker compose exec rabbitmq rabbitmqctl delete_queue complaint_created` and `docker compose exec rabbitmq rabbitmqctl delete_queue ai_analysis_completed`, then `docker compose up -d --build` (the messages still in the old queues are lost) |

A tenant's classifier layer (ADR-006) goes into the `classifier-models` volume with its registry,
`tenant_classifier_model_registry.yaml` (`docker compose cp <file or folder>
ai-microservice:/var/lib/complaints/classifier-models/`); the AI Microservice reads it without a restart.
