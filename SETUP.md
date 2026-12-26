# CampusOS Setup

## Prerequisites

- Docker Desktop
- Python 3.11+
- Node.js 20+
- npm

## 1. Configure environment files

From the repository root:

```powershell
Copy-Item .env.example .env
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.example frontend/.env
```

For local development, keep the database password consistent in these files:

- `.env` → `POSTGRES_PASSWORD`
- `backend/.env` → the password inside `DATABASE_URL`

Set these backend values for the default local login:

```env
ROOT_EMAIL=root@campusos.dev
ROOT_PASSWORD=ChangeMe123!
DEV_FIXED_PASSWORD_ENABLED=true
DEV_FIXED_PASSWORD=CampusOS123!
```

## 2. Start PostgreSQL and Redis

```powershell
docker compose up -d
docker compose ps
```

Both services should show `healthy` or `running`.

## 3. Install and prepare the backend

PowerShell:

```powershell
Set-Location backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m alembic upgrade head
python -m app.seed
```

Command Prompt (`cmd.exe`):

```bat
cd /d D:\Shubham\Personal\CampusOS\backend
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python -m alembic upgrade head
python -m app.seed
```

You can also run the migration without activating the virtual environment:

```bat
cd /d D:\Shubham\Personal\CampusOS\backend
.venv\Scripts\python.exe -m alembic upgrade head
```

## 4. Start the backend

Keep this terminal open:

```powershell
python -m app.run
```

Backend URL: `http://localhost:8000`

Health check: `http://localhost:8000/health`

## 5. Install and start the frontend

Open a new terminal:

```powershell
Set-Location frontend
npm install
npm run dev
```

Frontend URL: `http://localhost:5173`

## 6. Start backend and frontend together

From the repository root, install the root runner once:

```powershell
npm install
npm run dev
```

This starts both services in one terminal. The backend virtual environment must already exist at `backend/.venv`.

## 7. Development login

Root login:

- URL: `http://localhost:5173/root/login`
- Email: `root@campusos.dev`
- Password: `ChangeMe123!`

Create a school from the Root Console. The development Global Admin password is the value of `DEV_FIXED_PASSWORD` in `backend/.env`.

## 8. Verify Build Step 1

With PostgreSQL and Redis running:

```powershell
Set-Location backend
.\.venv\Scripts\Activate.ps1
python -m scripts.verify_step1
```

Expected output:

```text
Build Step 1 exit gate passed
```

## 9. Run checks

Backend:

```powershell
Set-Location backend
.\.venv\Scripts\Activate.ps1
python -m ruff check app tests scripts
python -m pytest -q
```

Frontend:

```powershell
Set-Location frontend
npm run lint
npm run build
```

## 10. Profile and MFA

After signing in, open the top-right profile menu and choose `Profile`.

- `General`: update name and email.
- `Notifications`: reserved for a future release.
- `Security`: update password.
- `MFA`: scan the QR code, enter the authenticator code, and save the recovery codes shown after enabling.
- `Skip for now`: leaves MFA disabled and can be reversed from the same page later.
- Profile picture upload is visible but intentionally disabled for now.

## 11. Stop services

```powershell
docker compose down
```

To remove local database and Redis data as well:

```powershell
docker compose down -v
```

## Troubleshooting migration errors

- `No module named alembic`: run the command from `backend`, or use `.venv\Scripts\python.exe` as shown above.
- `No config file 'alembic.ini'`: run the command from the `backend` directory.
- `Connection refused`: start Docker with `docker compose up -d` and check `docker compose ps`.
- `password authentication failed` or `database does not exist`: make sure `.env` and `backend/.env` use the same PostgreSQL database name, username, and password.

