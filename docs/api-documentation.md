# ProjectMentor API

Interactive API documentation: `http://localhost:8000/docs`

All project endpoints are prefixed with `/api/projects`.

## Projects

### Create project

`POST /api/projects`

Request:

```json
{"name":"My project","description":"Optional description"}
```

- `201` created
- `422` invalid or missing data
- `500` database failure

### List projects

`GET /api/projects`

- `200` project array
- `500` database failure

### Get project

`GET /api/projects/{project_id}`

- `200` project
- `404` project not found
- `500` database failure

### Replace project

`PUT /api/projects/{project_id}`

The request contains the complete project representation:

```json
{"name":"Replaced name","description":null}
```

- `200` updated project
- `404` project not found
- `422` invalid data
- `500` database failure

### Patch project

`PATCH /api/projects/{project_id}`

Only provided fields are changed:

```json
{"description":"Updated description"}
```

- `200` updated project
- `404` project not found
- `422` no fields or invalid data
- `500` database failure

### Delete project

`DELETE /api/projects/{project_id}`

- `204` deleted; associated analysis and embeddings cascade
- `404` project not found
- `500` database failure

## AI and analysis endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/projects/analyze` | Upload and analyze a ZIP |
| GET | `/api/projects/{id}/analysis` | Retrieve persisted analysis |
| POST | `/api/projects/{id}/embeddings` | Generate embeddings |
| POST | `/api/projects/{id}/retrieve` | Retrieve relevant chunks |
| POST | `/api/projects/{id}/ask` | Ask a grounded project question |
| POST | `/api/projects/{id}/assistant` | Project assistant with conversation |

The assistant returns `409` when the project has no indexed source evidence, `502` when source/question embedding or Groq fails, and `404` when the project does not exist. Groq authentication, model, quota and availability errors are returned as safe, actionable messages; secrets and raw provider response bodies are not returned.

Upload limits:
- Maximum archive size: 50 MB
- Filename must end in `.zip`
- Unsafe paths and invalid ZIPs are rejected
