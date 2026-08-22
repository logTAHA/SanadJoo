# SanadJoo

SanadJoo is a RAG (Retrieval-Augmented Generation) system.

## Table of Contents
- [Installation](#installation)
- [API Documentation](docs/api.md)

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
