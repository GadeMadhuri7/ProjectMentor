# ProjectMentor

ProjectMentor is an AI-powered project review, architecture analysis, improvement and interview preparation platform. Users create projects, upload ZIP archives, inspect evidence-backed findings, and ask project-specific questions using retrieval and Groq.

## Problem and objectives

Students and developers often receive source repositories without a clear explanation of architecture, technologies, quality risks or interview relevance. ProjectMentor turns a source archive into an explorable project analysis and provides grounded, project-specific assistance.

Objectives:
- preserve source code as evidence without executing it;
- provide project CRUD and persistent project context;
- detect technologies and architecture;
- support retrieval-augmented project questions;
- provide repeatable direct-local and Docker execution.

## Main features

- Project create, list, view, replace, patch and delete
- Safe ZIP upload with size and path-traversal protection
- Technology and source-code analysis
- Architecture, review and improvement views
- AI interview questions and project-specific assistant
- Embedding generation and retrieval
- Groq integration when configured
- Loading, validation and API error states

## Technology stack

React 19, Vite, Tailwind CSS, FastAPI, SQLAlchemy, PyMySQL, MySQL 8, Docker Compose, Nginx, Groq, sentence-transformers/OpenAI-compatible embeddings.

## Three-tier architecture

```text
Browser (React)
    |
    | REST /api
    v
FastAPI (validation, business logic, AI/RAG)
    |
    | SQLAlchemy
    v
MySQL (projects, analyses, embeddings)
```

The frontend never connects directly to MySQL. In Docker, the browser calls relative `/api` paths; Nginx proxies `/api` to the `backend` service.

## Database design

- `projects`: project metadata
- `project_analyses`: one analysis per project
- `project_chunk_embeddings`: reusable source chunks and vectors

Both child tables use `projects.id` foreign keys with `ON DELETE CASCADE`. SQLAlchemy relationships also cascade deletes.

Initialize Docker MySQL with `database/init.sql`. SQLAlchemy also calls `create_all` for application startup.

## Direct local execution on Windows

Install Python 3.12+, Node.js 20+ and MySQL 8.0 locally.

Create the database:

```sql
CREATE DATABASE projectmentor CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'projectmentor'@'localhost' IDENTIFIED BY 'change-me';
GRANT ALL PRIVILEGES ON projectmentor.* TO 'projectmentor'@'localhost';
FLUSH PRIVILEGES;
```

PowerShell:

```powershell
cd backend
Copy-Item .env.example .env
# Edit .env; set DATABASE_URL and optional AI credentials
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

In a second PowerShell window:

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

Open http://localhost:5173. Swagger is at http://localhost:8000/docs.

## Direct local execution on Linux

```bash
cd backend
cp .env.example .env
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Second terminal:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Configure MySQL and `DATABASE_URL` as shown above before starting the backend.

## Docker execution

Create root `.env`:

```powershell
Copy-Item .env.example .env
```

Set `MYSQL_ROOT_PASSWORD` and `MYSQL_PASSWORD`. Use the same application password in `MYSQL_PASSWORD`; Compose builds `DATABASE_URL` automatically.

Copy the backend runtime environment template because Compose uses it for the backend's non-secret settings:

```powershell
Copy-Item backend\.env.example backend\.env
```

Set `GROQ_API_KEY` in the root `.env` to a real key created in your Groq account. Compose passes it only to the backend; it is never built into or exposed to the frontend. `GROQ_MODEL` defaults to `openai/gpt-oss-120b`, and `GROQ_API_BASE_URL` defaults to Groq's OpenAI-compatible API endpoint.

Source indexing uses the local `BAAI/bge-small-en-v1.5` embedding model by default. Its model files are downloaded the first time embeddings are generated; no second hosted AI provider key is needed. After uploading and analyzing a ZIP, ProjectMentor automatically indexes its source chunks for assistant retrieval.

```powershell
docker compose config
docker compose build
docker compose up -d
docker compose ps
docker compose logs -f
```

Access:
- Frontend: http://localhost:5173
- API: http://localhost:8000
- Swagger: http://localhost:8000/docs
- Health: http://localhost:8000/api/health

To stop containers without deleting data:

```powershell
docker compose down
```

Do not use `docker compose down -v` unless database deletion is intentional.

## API documentation

Additional endpoint reference: [docs/api-documentation.md](docs/api-documentation.md). Interactive OpenAPI documentation is available through `/docs`.

Core project endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/projects` | Create |
| GET | `/api/projects` | List |
| GET | `/api/projects/{id}` | Retrieve |
| PUT | `/api/projects/{id}` | Replace name and description |
| PATCH | `/api/projects/{id}` | Modify provided fields |
| DELETE | `/api/projects/{id}` | Delete and cascade children |

## Testing

Backend:

```powershell
cd backend
python -m unittest discover -s tests -v
```

Frontend:

```powershell
cd frontend
npm run lint
npm run build
```

Docker:

```powershell
docker compose config
docker compose build
docker compose up -d
docker compose ps
docker compose logs
```

## Security

- Keep API keys in environment variables; never expose them to React.
- Keep `.env` files uncommitted.
- ZIP uploads are limited to 50 MB.
- ZIP entries are checked for traversal and link targets.
- Uploaded source is analyzed statically and is never executed.
- CORS is restricted to `FRONTEND_ORIGIN`.
- Pydantic validates request sizes and required fields.

## Troubleshooting

- **Database connection refused:** verify MySQL is running and `DATABASE_URL` host/user/password are correct.
- **Port already in use:** stop the conflicting process or change the published port.
- **Docker backend unhealthy:** inspect `docker compose logs backend` and database logs.
- **Frontend cannot reach API:** in Docker, confirm `/api` proxy; locally, confirm port 8000 and `VITE_API_BASE_URL`.
- **Groq authentication failed:** set a real `GROQ_API_KEY` in the root `.env`, then run `docker compose up -d --force-recreate backend`.
- **Assistant says there is no indexed evidence:** upload and analyze the project's ZIP archive. Analysis alone is not enough; the source chunks must also be indexed.
- **Source indexing fails:** check backend logs and ensure the backend container can download the configured local embedding model on first use.

## Project structure

```text
ProjectMentor/
├── backend/app/routes/
├── backend/app/services/
├── backend/tests/
├── database/init.sql
├── frontend/src/components/
├── frontend/src/api/
├── frontend/src/services/
├── docker-compose.yml
└── docs/
```
