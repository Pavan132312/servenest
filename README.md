# ServeNest

ServeNest is a home services marketplace built with React, Python/FastAPI, and MySQL. The root HTML files are the earlier GitHub Pages prototype; the new full-stack application lives in `frontend/` and `backend/`.

## Stack

- React + Vite frontend
- FastAPI backend (Python 3.11+)
- MySQL 8.4 LTS with SQLAlchemy and Alembic
- Opaque server-side sessions; passwords hashed with Argon2id

## Run locally (Windows PowerShell)

Install Python 3.11+, Node.js, and Docker Desktop with Docker Compose. From the repository root:

```powershell
Copy-Item .env.example .env
Copy-Item backend/.env.example backend/.env
```

Create a root `.env` file (used by Compose) with separate strong local database passwords:

```dotenv
MYSQL_PASSWORD=replace-with-a-strong-local-password
MYSQL_ROOT_PASSWORD=replace-with-a-different-strong-local-password
```

Edit `backend/.env`: set `APP_SECRET_KEY` to a random value of at least 32 characters, and set the password in `DATABASE_URL` to exactly the value of `MYSQL_PASSWORD`. Do not commit either `.env` file.

Start MySQL and the API:

```powershell
docker compose up -d mysql
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
$env:DISABLE_SQLALCHEMY_CEXT = "1"
pip install --no-binary=sqlalchemy -e .
alembic upgrade head
uvicorn app.main:app --reload
```

In another terminal, start React:

```powershell
cd frontend
npm install
npm run dev
```

Open <http://127.0.0.1:5173>. Vite forwards `/api` requests to FastAPI on port 8000. API docs are available at <http://127.0.0.1:8000/api/docs> during development.

The SQLAlchemy install above uses its supported pure-Python fallback so it also works where Windows Application Control blocks downloaded native extensions.

To install development checks and run the API integration suite from `backend`:

```powershell
$env:DISABLE_SQLALCHEMY_CEXT = "1"
pip install --no-binary=sqlalchemy -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest -q
```

The API tests use a temporary SQLite database and do not modify the configured MySQL database.

## Deploy to Railway

The repository includes a production Docker build and Railway configuration. Railway can build from the GitHub repository and will run Alembic migrations before deploying the app. The Docker image serves the React build and FastAPI from the same origin.

1. Push the repository to GitHub and connect that repository to a new Railway project.
2. Add a MySQL service to the same Railway project.
3. In the app service variables, set:

   ```dotenv
   APP_ENV=production
   APP_ORIGIN=https://YOUR-APP.up.railway.app
   APP_SECRET_KEY=<a unique random secret with at least 32 characters>
   COOKIE_SECURE=true
   TRUSTED_HOSTS=YOUR-APP.up.railway.app
   DATABASE_URL=${{MySQL.MYSQL_URL}}
   ```

   Replace `MySQL` with the exact name of your Railway MySQL service and replace the app host after Railway generates it. Railway's `mysql://` connection URL is adapted to the installed PyMySQL driver by the app.
4. Generate a public HTTPS domain in the app service settings. Keep MySQL private to the Railway project.
5. Review Railway's usage and billing page before enabling a paid plan. The Hobby plan currently has a $5 monthly minimum, and resource use above its included $5 credit is charged separately.
6. After the deployment is healthy, open the generated domain and check `/api/health` returns `{"status":"ok"}`.

Create the first administrator after deployment by running `python -m app.cli admin@example.com "ServeNest Admin"` in the app service shell. The command prompts for a password; do not add an admin password to service variables or source control.

Railway's free plan and limits can change. Check current [Railway pricing](https://railway.com/pricing) before creating services. The existing GitHub Pages URL remains the static prototype; the new hosted app will use its Railway domain unless a custom domain is configured.

To create the first administrator, run from `backend` after migration:

```powershell
py -m app.cli admin@example.com "ServeNest Admin"
```

Do not expose an admin registration form. The command prompts for a unique strong password without echoing it to the terminal.

## Included API flows

- Register and sign in as a customer or professional
- Browse approved professionals and filter by service and city
- Request a booking, manage booking status, and review completed work
- Customers post jobs; approved professionals see matching jobs and can apply
- Admin reviews pending professional profiles

All protected actions are authorized on the server and scoped to the signed-in account. Worker contact and job address data are withheld from public browse/feed responses.

## Security and production

No application can be guaranteed “hack-proof.” This project uses safer defaults including Argon2id password hashes, HttpOnly server-side session cookies, session rotation, CSRF and Origin checks, login throttling, trusted host checks, and role/ownership checks in API handlers. It still needs a security review, monitoring, backups, and operational controls before handling real customers or payments.

For production, set `APP_ENV=production`, `COOKIE_SECURE=true`, a strong unique `APP_SECRET_KEY`, the deployed site origin, and an exact comma-separated `TRUSTED_HOSTS` list. Serve behind HTTPS, use a managed or otherwise secured MySQL service, restrict database network access to the API, and run Alembic migrations as a deployment step. Keep secrets in the backend host’s secret manager, never in GitHub Pages or the React bundle. In production FastAPI serves the built frontend and API from one origin.

GitHub Pages only serves static files; it cannot run this Python API or protect database credentials. The existing URL <https://pavan132312.github.io/servenest> remains the static prototype until a backend-capable host is configured and the domain is pointed at the full-stack deployment.

## Repository layout

```text
frontend/       React UI and Vite configuration
backend/app/    FastAPI application, API routes, models and security
backend/migrations/  Alembic migration environment and initial schema
*.html          Earlier static prototype pages
app.js          Earlier prototype behavior
style.css       Earlier prototype styling
```
