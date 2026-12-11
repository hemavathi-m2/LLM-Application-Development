# LLM Chat API

## Project Overview

This project is a backend chat application built using FastAPI, PostgreSQL and Google Gemini API.

It supports API key authentication, chat sessions, message history, streaming responses, rate limiting and token usage tracking.

## Technologies Used

- Python
- FastAPI
- PostgreSQL
- SQLAlchemy
- Google Gemini API
- Pytest

## Project Architecture

- `main.py` - API routes and streaming chat logic.
- `app/auth.py` - API key authentication.
- `app/database.py` - Database connection.
- `app/models.py` - Database models.
- `tests/` - Automated tests.
- `.env` - Environment variables.

## Features

- API key authentication.
- Create and list chat sessions.
- Retrieve conversation history.
- Stream Gemini responses.
- Rate limit API requests.
- Track token usage and estimated cost.
- Automated tests with coverage.

## Setup Instructions

1. Clone the repository.
2. Create a virtual environment:

   ```powershell
   python -m venv venv
   ```

3. Activate the environment:

   ```powershell
   .\venv\Scripts\Activate.ps1
   ```

4. Install dependencies:

   ```powershell
   pip install fastapi uvicorn sqlalchemy psycopg2-binary python-dotenv google-genai tenacity pytest pytest-cov httpx
   ```

5. Create a `.env` file using `.env.example` as a reference.
6. Add your Gemini API key, PostgreSQL database URL and application API key.
7. Make sure PostgreSQL is running and the database is available.

## Environment Variables

```env
GEMINI_API_KEY=your_gemini_api_key
DATABASE_URL=your_database_url
API_KEY=your_application_api_key
MODEL=gemini-3.5-flash-lite
```

## Run the Application

```powershell
uvicorn main:app --reload
```

API documentation:

`http://127.0.0.1:8000/docs`

## API Endpoints

- GET /usage – Returns total sessions, total tokens, and estimated total cost.

| Method | Endpoint