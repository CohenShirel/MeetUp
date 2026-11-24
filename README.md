# MeetUp

A full-stack authentication application built with React, FastAPI, Supabase, and Docker Compose.

## Features

- User registration and login
- Email validation
- Duplicate account prevention
- Secure password hashing with bcrypt
- Supabase PostgreSQL integration
- Dockerized frontend and backend
- Interactive API documentation

## Tech Stack

- React 18
- Python 3.11
- FastAPI
- Supabase
- PostgreSQL
- Docker Compose

## Project Structure

```text
MeetUp/
├── client/              # React frontend
├── server/              # FastAPI backend
├── .env.example
├── .gitignore
└── docker-compose.yml
```

## Setup

Create the environment file:

```bash
cp .env.example .env
```

Add your Supabase credentials:

```env
SUPABASE_URL=https://YOUR_PROJECT_ID.supabase.co
SUPABASE_KEY=YOUR_SUPABASE_SECRET_KEY
```

Start the application:

```bash
docker compose up --build
```

## Services

- Frontend — http://localhost:3000
- API documentation — http://localhost:8000/docs
- API health check — http://localhost:8000/api/health
- Database health check — http://localhost:8000/api/db-health

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/register` | Register a new user |
| `POST` | `/api/login` | Authenticate an existing user |
| `GET` | `/api/health` | Check API availability |
| `GET` | `/api/db-health` | Check database connectivity |

## Stop the Application

```bash
docker compose down
```

## Security

Passwords are hashed with bcrypt before storage. Supabase credentials are stored in `.env`, which is excluded from Git.
