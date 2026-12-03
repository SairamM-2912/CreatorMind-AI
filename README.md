# CreatorMind AI

**Your Content. Your Audience. Your AI Strategist.**

CreatorMind AI is a full-stack Creator Intelligence Platform that connects to a creator's YouTube channel via read-only Google OAuth 2.0, synchronises channel metadata, videos, public comments, and authorised YouTube Analytics reports, builds a persistent **Creator DNA** profile (backed by PostgreSQL + `pgvector`), and powers 10 specialised Google Gemini AI modules.

---

## Architecture

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Framer Motion, Lucide React, Recharts
- **Backend:** Python, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic
- **AI:** Google Gemini (`google-genai` SDK) with configurable `GEMINI_MODEL`, structured JSON outputs, embeddings (`GEMINI_EMBEDDING_MODEL`), retry handling, and `AIUsageLog` tracking
- **Database:** PostgreSQL + `pgvector` in production (with automatic SQLite fallback for zero-dependency local development)
- **Integrations:** Google OAuth 2.0 (read-only YouTube scopes), YouTube Data API v3, YouTube Analytics API, Google Trends RSS & Hacker News public feeds, FFmpeg media inspection
- **Deployment:** Single-container Docker service on Google Cloud Run serving both the FastAPI `/api/*` endpoints and the built React SPA

---

## 1. Local Setup

### Prerequisites
- Python 3.11+
- Node.js 20+
- Optional: PostgreSQL 15+ with `pgvector` extension, FFmpeg

### Backend Setup

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
cp ../.env.example .env
# Edit .env with your GEMINI_API_KEY, GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, SESSION_SECRET, ENCRYPTION_KEY

uvicorn app.main:app --reload --port 8080
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:5173`. Vite proxies `/api/*` requests to `http://localhost:8080`.

---

## 2. Google OAuth 2.0 & YouTube API Setup

1. In [Google Cloud Console](https://console.cloud.google.com/), enable:
   - **YouTube Data API v3**
   - **YouTube Analytics API**
2. Configure the OAuth Consent Screen and add read-only scopes:
   - `https://www.googleapis.com/auth/youtube.readonly`
   - `https://www.googleapis.com/auth/yt-analytics.readonly`
   - `openid`, `https://www.googleapis.com/auth/userinfo.email`
3. Create an **OAuth 2.0 Client ID (Web application)** and add authorised redirect URIs:
   - Local: `http://localhost:8080/api/auth/google/callback`
   - Production: `https://<your-cloud-run-url>/api/auth/google/callback`

---

## 3. Operating Modes

- **Real Account Mode:** Connects via real Google OAuth 2.0, stores Fernet-encrypted tokens, syncs real YouTube data, and runs live Gemini generation.
- **Demo Mode:** Uses a strictly isolated sample creator (*Aarav Builds*) with clearly labelled sample analytics and Creator DNA. Never mixed with real account data.

---

## 4. Google Cloud Run Deployment

1. Build and push with Cloud Build (or Docker):
   ```bash
   gcloud builds submit --config cloudbuild.yaml .
   ```
2. Configure environment variables / Secret Manager secrets on your Cloud Run service:
   - `ENVIRONMENT=production`
   - `GEMINI_API_KEY`
   - `GEMINI_MODEL=gemini-2.5-flash`
   - `GOOGLE_CLIENT_ID`
   - `GOOGLE_CLIENT_SECRET`
   - `GOOGLE_REDIRECT_URI=https://<your-service-url>/api/auth/google/callback`
   - `FRONTEND_URL=https://<your-service-url>`
   - `DATABASE_URL=postgresql+psycopg://...` (Cloud SQL PostgreSQL with `pgvector`)
   - `SESSION_SECRET` & `ENCRYPTION_KEY`
3. Verify health check at `GET /api/health`.
