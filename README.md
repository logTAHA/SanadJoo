# SanadJoo

SanadJoo is a RAG (Retrieval-Augmented Generation) system.

## Table of Contents
- [Installation](#installation)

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

### 3. Build and run the containers
Build the Docker images and start the containers in the background:
```bash
docker compose up -d --build
```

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
