# SanadJoo API Documentation

SanadJoo is a RAG system: you upload documents, they get chunked and embedded, and then you ask questions that are answered strictly from your documents.

## Interactive Docs (Swagger)

| URL | Description |
|---|---|
| `/api/docs/` | **Swagger UI** — explore and test all endpoints interactively |
| `/api/redoc/` | ReDoc — read-only reference |
| `/api/schema/` | Raw OpenAPI 3 schema |

## Admin Panel

Manage everything through a UI at `http://localhost:8000/admin` (default: `admin` / `admin`):

- **Documents** — upload documents, choose chunking strategy, follow processing status.
- **Conversations** — ask questions via the built-in **Ask a Question** form.
- **Messages** — each answer stores its `context_chunks` (the exact chunks used to generate it) for auditing.

## Endpoints

### Documents

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/documents/` | List all documents |
| `POST` | `/api/documents/` | Upload a document — multipart fields: `title`, `file`, `chunking_strategy` (`recursive` \| `semantic`), `is_hierarchical` |
| `GET` | `/api/documents/{id}/` | Document detail — check `status`; `completed` means it is indexed and searchable |
| `PUT` / `PATCH` | `/api/documents/{id}/` | Update a document |
| `DELETE` | `/api/documents/{id}/` | Delete a document |

Processing (extraction → chunking → embedding) runs asynchronously in the Celery worker; poll the `status` field.

### Conversations

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/conversations/` | List conversations |
| `POST` | `/api/conversations/` | Create a conversation |
| `GET` | `/api/conversations/{id}/` | Conversation detail with all messages |
| `PUT` / `PATCH` | `/api/conversations/{id}/` | Update (e.g. rename title) |
| `DELETE` | `/api/conversations/{id}/` | Delete a conversation and its messages |
| `POST` | `/api/conversations/{id}/ask/` | Ask a question — body: `question` (required), `k` (chunks to retrieve, default `5`, max `20`) |

The `ask` endpoint returns `answer` (grounded only in the retrieved chunks, cited as `[1]`, `[2]`), `context_chunks` (the exact chunks used), and `message_id`; both the question and answer are saved in the conversation.
