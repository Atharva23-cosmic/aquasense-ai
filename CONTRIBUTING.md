# Collaborating on AquaSense AI

Welcome! Follow this guide so your local environment matches the team setup without exposing database passwords or API keys.

---

## 1. Security Rules (Mandatory)
- **Never commit `.env`, `.env.txt`, `*.db`, or API keys.** Only `.env.example` templates are tracked in Git.
- **Never paste `DATABASE_URL` passwords or `SUPABASE_SECRET_KEY` into code, PRs, or issues.** Share secrets with teammates only via an encrypted/private channel or create a separate Supabase collaborator role.
- **Do not commit large raw datasets (`*.csv` > 100 MB) or `.zip` archives.** Keep `waterborne_disease_dataset.csv` one directory *above* the repo (`../waterborne_disease_dataset.csv`).

---

## 2. First-Time Collaborator Setup

1. **Clone the repository**
   ```bash
   git clone <YOUR_GITHUB_REPO_URL>
   cd AquaSense-AI
   ```

2. **Create & activate Python virtual environment**
   - Windows (PowerShell):
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     pip install -r backend\requirements.txt
     ```
   - macOS / Linux:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     pip install -r backend/requirements.txt
     ```

3. **Configure Backend Environment (`backend/.env`)**
   - Copy `backend/.env.example` → `backend/.env`.
   - **Option A — Connect to shared Supabase PostgreSQL:** Fill in `DATABASE_URL` (Session Pooler URI, port `5432`), `SUPABASE_URL`, and `SUPABASE_PUBLISHABLE_KEY` provided privately by the project owner.
   - **Option B — Offline Local Development (SQLite):** Leave `DATABASE_URL` empty/commented out; FastAPI automatically runs against a local `backend/aquasense.db` file and seeds demo Pune data on startup.

4. **Install Frontend Dependencies**
   ```bash
   cd frontend
   npm install
   ```

---

## 3. Git Branching & Pre-Push Verification

1. Create a feature branch before editing:
   ```bash
   git checkout -b feature/your-task-name
   ```
2. Run both verification checks before committing:
   ```bash
   # Backend tests (uses isolated temp SQLite DB)
   python -m pytest backend/tests/test_api.py -v

   # Frontend TypeScript & Vite build
   cd frontend && npm run build
   ```
3. Verify no secret files appear in staging:
   ```bash
   git status
   ```
   Confirm `backend/.env`, `backend/.env.txt`, `.venv/`, `node_modules/`, and `*.db` do **not** appear in `git status`.
4. Commit and open a Pull Request into `main`.
