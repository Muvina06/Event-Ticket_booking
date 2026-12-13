# Event Ticket Booking System

Full-stack Incubyte TDD Kata implementation.

## Stack
React + Tailwind CSS (Vite), FastAPI, SQLite, JWT authentication.

## Backend setup
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
API docs: http://127.0.0.1:8000/docs

Demo admin: `admin@example.com` / `Admin123!` (change for real use).

## Frontend setup
Open another terminal:
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173.

## Tests
```bash
cd backend
pytest -q
```
Record the actual test output in `TEST_REPORT.md` after running tests.

## Features
Registration/login, protected event browsing/search, admin event management, ticket booking, booking history and cancellation. SQLite stores users, events and bookings.

## My AI Usage
I used ChatGPT as a support tool to understand the assessment requirements, plan the API routes, think through validation cases, and troubleshoot implementation issues. I treated suggestions as a starting point and reviewed the code against the business rules. AI helped me work through unfamiliar parts faster, but I need to understand the implementation and tests well enough to explain and maintain them myself.

The assessment requires the actual AI conversation export in `prompts/`. Add the complete, unedited export there; this README is not a replacement for that history.
