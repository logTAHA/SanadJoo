# SanadJoo

SanadJoo is a RAG (Retrieval-Augmented Generation) system.

## Table of Contents
- [Installation](#installation)
- [API Documentation](docs/api.md)
- [Sample Documents](#sample-documents)
- [Screenshots](#screenshots)

## Installation

This project is fully dockerized. To run the project locally, you need to have [Docker](https://docs.docker.com/get-docker/) and [Docker Compose](https://docs.docker.com/compose/install/) installed on your machine.

Follow these steps to set up and run the project:

### 1. Clone the repository
```bash
git clone https://github.com/logTAHA/SanadJoo
cd SanadJoo
```

### 2. Set up environment variables
The project requires environment variables to run. An example file for Docker is provided.

Copy the example Docker environment file:
```bash
cp .env.docker.example .env
```
Open the `.env` file and modify the following variables according to your needs:
- `POSTGRES_PASSWORD`: Change this to a secure password for your database.
- `AI_API_KEY` and `EMBEDDING_API_KEY`: Put your actual API keys here.
- `AI_MODEL_NAME` and `EMBEDDING_MODEL_NAME`: These represent the LLM and Embedding models. Change them if you prefer to use different models.
- `AI_BASE_URL` and `EMBEDDING_BASE_URL`: Do not change these if you are using OpenRouter. If you are using a different API provider, update these URLs accordingly.

### 3. Run the containers
By default, the project pulls the prebuilt images from Docker Hub ([sanadjoo-web](https://hub.docker.com/repository/docker/logtaha/sanadjoo-web) and [sanadjoo-worker](https://hub.docker.com/repository/docker/logtaha/sanadjoo-worker)) and starts the containers in the background:
```bash
docker compose up -d
```
These images are automatically rebuilt and pushed to Docker Hub by GitHub Actions on every push to the `main` branch, so `docker compose up -d` always gives you the latest version.

#### Building locally (optional)
If you want to build the images from the source code yourself instead of pulling them (for example, when developing or testing local changes), use the dedicated build compose file:
```bash
docker compose -f docker-compose.build.yml up -d --build
```
This variant mounts your local source code into the containers and runs the web service with the Django development server (`runserver`), so code changes are picked up without rebuilding.

### 4. Access the application
The setup is automated! Once the containers are running, the application will automatically:
- Apply database migrations
- Create a default admin user

You can access the application at:
- **Web App:** http://localhost:8000
- **Django Admin:** http://localhost:8000/admin (Username: `admin` | Password: `admin`)

### Troubleshooting / Logs
To view the logs of the running containers:
```bash
docker compose logs -f
```

To stop the containers:
```bash
docker compose down
```

## Sample Documents

Ready-to-use test documents live in [`docs/sample/`](docs/sample/):

- [`english.docx`](docs/sample/english.docx) — an English document for testing the RAG pipeline.
- [`english-questions.txt`](docs/sample/english-questions.txt) — questions about the English document: 4 **related** questions (the system should answer them with citations) and 2 **unrelated** ones (the system should honestly say the answer is not in the documents — a good hallucination test).
- [`persian-ai-generated.docx`](docs/sample/persian-ai-generated.docx) — an AI-generated Persian document for testing Persian QA.

To try them: upload a document via the admin panel or the API, wait until its status becomes `completed`, then ask the sample questions in a conversation.

## Screenshots

| Admin Login | Admin Dashboard |
|:---:|:---:|
| ![Admin login page](docs/screenshots/01%20admin%20login%20page.png) | ![Admin dashboard](docs/screenshots/02%20admin%20dashboard.png) |
| **Document Add** | **Document Added** |
| ![Document add page](docs/screenshots/03%20document%20add%20page.png) | ![Document added](docs/screenshots/04%20document%20added.png) |
| **Conversations Dashboard** | **Create Conversation** |
| ![Conversations dashboard](docs/screenshots/5%20conversations%20dashboard.png) | ![Create conversations](docs/screenshots/6%20create%20conversations.png) |
| **Conversation Detail — Ask a Question & Message History** | |
| ![Conversation detail and ask question and message history](docs/screenshots/7%20conversation%20detail%20and%20ask%20qus%20and%20msg%20history.png) | |
