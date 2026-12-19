# Development Guide
Use root .env for local configuration. Start database infrastructure with Docker Compose after Docker registry credential access is working. Backend: create backend/.venv, install backend/requirements.txt, then run uvicorn from backend. Frontend: npm install and npm run dev. Run pytest in backend and npm run build in frontend.
