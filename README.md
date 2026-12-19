# ProjectMentor – Dockerized Application

ProjectMentor is an AI-powered project review and interview preparation platform.

## Technology Stack

- **Frontend:** React, Vite
- **Backend:** Python, FastAPI
- **Database:** MySQL 8.0
- **Containerization:** Docker and Docker Compose
- **AI Integration:** Groq API and embedding services

## Prerequisites

Install the following before running the application:

- Git
- Docker Desktop
- Docker Compose (included with Docker Desktop)

No separate Python, Node.js, or MySQL installation is required.

## Setup Instructions

### 1. Clone the repository

Clone the ProjectMentor GitHub repository and open its folder in PowerShell.

### 2. Configure environment variables

Create the root environment file:

```powershell
Copy-Item .env.example .env
```

Create the backend environment file:

```powershell
Copy-Item backend\.env.example backend\.env
```

Update the root `.env` with your own database passwords.

Update `backend/.env` with valid Groq and embedding API credentials and model settings for AI features.

### 3. Start the application

Make sure Docker Desktop is running.

Execute:

```powershell
docker compose up -d --build
```

Docker Compose will build and start the frontend, backend, and MySQL database containers.

### 4. Access the application

- Frontend: http://localhost:5173
- Backend: http://localhost:8000
- Backend health check: http://localhost:8000/api/health

### 5. Check container status

```powershell
docker compose ps
```

### 6. View application logs

```powershell
docker compose logs -f
```

### 7. Stop the application

```powershell
docker compose down
```

The MySQL database uses a persistent Docker volume, so normal container shutdown and recreation will preserve database data.

**Important:** Avoid `docker compose down -v` unless you intentionally want to delete the database volume and its stored data.

## Docker Architecture

The application runs using three containers:

1. **Frontend:** React + Vite
2. **Backend:** FastAPI
3. **Database:** MySQL 8.0

Docker Compose manages the containers and their internal network connections.

## Project Structure

```text
ProjectMentor/
├── backend/
│   ├── Dockerfile
│   ├── .dockerignore
│   └── app/
├── frontend/
│   ├── Dockerfile
│   ├── .dockerignore
│   └── src/
├── .dockerignore
├── .env.example
├── docker-compose.yml
└── README.md
```