# CreatorMind AI

<p align="center">

  **Your Content. Your Audience. Your AI Strategist.**

  An AI-powered Creator Intelligence Platform that transforms YouTube channel data into actionable insights, smarter content strategies, and personalised growth opportunities.

</p>

---

## 🚀 Overview

**CreatorMind AI** is a full-stack Creator Intelligence Platform designed to help content creators understand their audience, improve content performance, discover emerging trends, and make data-driven creative decisions.

The platform securely connects to a creator's YouTube channel through **read-only Google OAuth 2.0**, synchronises channel metadata, videos, public comments, and authorised YouTube Analytics reports, and builds a persistent, personalised **Creator DNA** profile.

Powered by Google's Gemini AI models, CreatorMind AI provides 10 specialised AI modules that work together to deliver personalised creator intelligence.

Unlike generic AI content generators, CreatorMind AI uses a creator's actual channel data, audience signals, content history, and preferences to produce context-aware recommendations.

### ✨ Key Highlights

- 🔐 Secure Google OAuth 2.0 authentication with read-only YouTube access.
- 🧬 Persistent Creator DNA profiling and semantic memory.
- 🤖 10 specialised Google Gemini-powered AI modules.
- 📊 YouTube channel and video analytics synchronisation.
- 🌍 Multilingual content adaptation for English, Hindi, and Marathi.
- 📈 Trend intelligence powered by Google Trends and Hacker News.
- 🎯 Personalised content recommendations and growth opportunities.
- 🧠 Creator Digital Twin for AI-powered simulations.
- 🧪 Isolated Demo Mode with sample creator data.
- ☁️ Cloud Run deployment with a single-container architecture.

---

## 🧠 Core AI Modules

CreatorMind AI includes 10 specialised modules designed to cover different aspects of the creator growth journey.

| # | Module | Description |
|---|---|---|
| 1 | **Creator DNA** | Builds a persistent creator profile based on content style, audience, preferences, and channel characteristics. |
| 2 | **Trend-to-Opportunity AI** | Identifies emerging trends and converts them into relevant content opportunities. |
| 3 | **Content X-Ray** | Analyses content performance using actual YouTube metrics and separate AI assessments, with optional FFmpeg media inspection. |
| 4 | **Smart Content Repurposing** | Converts existing content into 8 editable content formats. |
| 5 | **Audience Emotion Mapper** | Analyses audience signals to uncover emotional patterns and audience insights. |
| 6 | **Content Gap Finder** | Identifies potential content gaps and unexplored opportunities. |
| 7 | **AI Hook Doctor** | Evaluates hooks using a 5-dimension heuristic rubric and generates 5 alternative hooks. |
| 8 | **Multilingual Creator Studio** | Adapts content into English, Hindi, and Marathi while preserving its intended message. |
| 9 | **Creator Collaboration Matcher** | Identifies potential creator collaboration opportunities. |
| 10 | **Creator Digital Twin** | Simulates creator-related scenarios using the creator's persistent profile and available intelligence. |

---

## 🧬 Creator DNA Engine

Creator DNA is the foundation of CreatorMind AI.

It creates a persistent intelligence profile for each creator by combining:

- Channel metadata and information.
- Video history and content characteristics.
- Public audience comments.
- Authorised YouTube Analytics reports.
- Creator preferences and feedback.
- AI-generated insights and semantic memories.

The platform stores creator information in PostgreSQL and uses `pgvector` for semantic memory retrieval.

Creator DNA profiles are editable and approvable, allowing creators to maintain control over their personalised AI context.

---

## 🏗️ System Architecture

CreatorMind AI follows a full-stack architecture with a React frontend, FastAPI backend, PostgreSQL database, and Gemini-powered AI services.

### Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React 18, TypeScript, Vite |
| Styling & UI | Tailwind CSS, Framer Motion, Lucide React |
| Data Visualisation | Recharts |
| Backend | Python, FastAPI, Pydantic v2 |
| ORM & Migrations | SQLAlchemy 2.0, Alembic |
| AI Integration | Google Gemini, `google-genai` SDK |
| Embeddings | Gemini Embedding Models |
| Database | PostgreSQL, pgvector |
| Local Database | SQLite fallback |
| Authentication | Google OAuth 2.0, bcrypt, signed HttpOnly cookies |
| YouTube Integration | YouTube Data API v3, YouTube Analytics API |
| External Data | Google Trends RSS, Hacker News public feeds |
| Media Processing | FFmpeg |
| Deployment | Docker, Google Cloud Run, Cloud Build |

### Architecture Flow

```text
                ┌─────────────────────────┐
                │       CREATOR           │
                └────────────┬────────────┘
                             │
                             ▼
                ┌─────────────────────────┐
                │     REACT FRONTEND      │
                │  TypeScript + Vite      │
                └────────────┬────────────┘
                             │
                             ▼
                ┌─────────────────────────┐
                │      FASTAPI BACKEND    │
                │ Authentication & APIs   │
                └────────────┬────────────┘
                             │
             ┌───────────────┼────────────────┐
             │               │                │
             ▼               ▼                ▼
      ┌─────────────┐ ┌─────────────┐ ┌────────────────┐
      │  YOUTUBE    │ │   GEMINI    │ │   EXTERNAL     │
      │    APIs     │ │  AI ENGINE  │ │   DATA FEEDS   │
      └──────┬──────┘ └──────┬──────┘ └────────────────┘
             │               │
             └───────┬───────┘
                     │
                     ▼
           ┌──────────────────────┐
           │    CREATOR DNA       │
           │ Semantic Memory      │
           │ Personalised Context │
           └──────────┬───────────┘
                      │
                      ▼
           ┌──────────────────────┐
           │    POSTGRESQL        │
           │    + pgvector        │
           └──────────────────────┘
```

---

## 📁 Project Structure

```text
CreatorMind-AI/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── models.py
│   │   ├── database.py
│   │   │
│   │   ├── auth.py
│   │   ├── security.py
│   │   ├── youtube_service.py
│   │   ├── youtube.py
│   │   │
│   │   ├── gemini_service.py
│   │   ├── creator_dna_service.py
│   │   ├── modules_service.py
│   │   ├── trend_service.py
│   │   ├── media_service.py
│   │   └── demo_service.py
│   │
│   ├── alembic/
│   ├── requirements.txt
│   └── alembic.ini
│
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   ├── components/
│   │   └── ...
│   │
│   ├── package.json
│   └── vite.config.ts
│
├── Dockerfile
├── cloudbuild.yaml
├── .env.example
└── README.md
```

---

## ⚙️ Local Installation & Setup

### Prerequisites

Make sure the following tools are installed:

- Python 3.11+
- Node.js 20+
- npm
- Git

**Optional:**

- PostgreSQL 15+ with the `pgvector` extension.
- FFmpeg for media inspection features.

### 1. Clone the Repository

```bash
git clone <YOUR_REPOSITORY_URL>
cd CreatorMind-AI
```

### 2. Configure Environment Variables

Create a `.env` file in the project root using the provided template:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Configure the required credentials:

```env
GEMINI_API_KEY=your_gemini_api_key

GEMINI_MODEL=gemini-2.5-flash
GEMINI_EMBEDDING_MODEL=your_embedding_model

GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret

SESSION_SECRET=your_session_secret
ENCRYPTION_KEY=your_fernet_encryption_key

ENVIRONMENT=development
```

Add the remaining database and application settings according to `.env.example`.

> **Important:** Never commit your `.env` file or expose API keys and OAuth credentials publicly.

### 3. Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it:

**Windows:**

```powershell
.venv\Scripts\activate
```

**macOS / Linux:**

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the FastAPI server:

```bash
uvicorn app.main:app --reload --port 8080
```

Backend available at: `http://localhost:8080`

Interactive API documentation: `http://localhost:8080/docs`

### 4. Frontend Setup

Open another terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

Frontend available at: `http://localhost:5173`

Vite automatically proxies `/api/*` requests to the backend at `http://localhost:8080`.

---

## 🔑 Google OAuth 2.0 & YouTube API Configuration

CreatorMind AI uses Google OAuth 2.0 to securely connect creator accounts.

### Step 1: Configure Google Cloud

Visit the [Google Cloud Console](https://console.cloud.google.com/) and create or select a project.

Enable the following APIs:

1. YouTube Data API v3
2. YouTube Analytics API

### Step 2: Configure OAuth Consent Screen

Configure your OAuth consent screen and add the required scopes:

```text
https://www.googleapis.com/auth/youtube.readonly
https://www.googleapis.com/auth/yt-analytics.readonly
openid
https://www.googleapis.com/auth/userinfo.email
```

These permissions allow the application to access authorised YouTube channel information and analytics without requesting channel-management permissions.

### Step 3: Create OAuth Credentials

Create an OAuth 2.0 Client ID with the application type **Web application**.

Add the following authorised redirect URIs:

**Local Development**

```text
http://localhost:8080/api/auth/google/callback
```

**Production**

```text
https://<your-cloud-run-url>/api/auth/google/callback
```

Add the generated credentials to your `.env` file.

---

## 🔄 Operating Modes

CreatorMind AI supports two isolated operating modes.

### 1. Real Account Mode

Connects to a creator's actual YouTube account.

Features:

- Real Google OAuth 2.0 authentication.
- Encrypted OAuth token storage using Fernet.
- Automatic token refresh.
- Real channel and video synchronisation.
- Authorised YouTube Analytics reports.
- Personalised Creator DNA generation.
- Live Gemini AI processing.

### 2. Demo Mode

Provides a sample creator experience using a predefined creator profile.

**Sample Creator:** Aarav Builds

Features:

- Sample channel information.
- Preloaded analytics.
- Sample Creator DNA.
- AI module demonstrations.

Demo Mode is strictly isolated from Real Account Mode through an explicit interface toggle. Sample information is clearly labelled and is never mixed with real creator account data.

---

## 🔐 Security & Privacy

Security is an important part of CreatorMind AI's architecture.

Implemented security measures include:

- Google OAuth 2.0 with read-only YouTube scopes.
- Bcrypt password hashing.
- Signed HttpOnly session cookies.
- Fernet-encrypted OAuth credential storage.
- Automatic OAuth token refresh.
- User-level data isolation.
- Separate Demo and Real Account data.
- Account disconnection and data-wipe functionality.
- Full account deletion support.
- Gemini API availability guards.
- AI usage logging through `AIUsageLog`.

The platform does not request YouTube channel-management permissions.

---

## 🗄️ Database Architecture

The backend uses SQLAlchemy 2.0 with Alembic migrations.

- **Production:** PostgreSQL with the `pgvector` extension.
- **Local Development:** Automatic SQLite fallback for zero-dependency development.

### Core Database Models

| Category | Models |
|---|---|
| User & Authentication | User, OAuthCredential, ConnectedYouTubeAccount |
| Channel & Content | Channel, Video, Comment, Transcript |
| Analytics | VideoAnalyticsSnapshot |
| Creator Intelligence | CreatorDNAProfile, CreatorMemoryChunk, CreatorPreference |
| AI Processing | ContentAnalysis, GeneratedContent, AudienceInsight |
| Discovery | TrendRecord, CollaborationMatch |
| Simulation | DigitalTwinSimulation |
| Monitoring | AIUsageLog, BackgroundJob |

PostgreSQL supports vector-based semantic retrieval using cosine distance through `pgvector`. SQLite uses a cosine similarity fallback for local development.

---

## 🤖 Gemini AI Integration

CreatorMind AI integrates Google's official `google-genai` SDK.

Key implementation details:

- Configurable Gemini generation model through `GEMINI_MODEL`.
- Configurable embedding model through `GEMINI_EMBEDDING_MODEL`.
- Pydantic-validated structured JSON responses.
- Retry handling with exponential backoff.
- AI usage tracking through `AIUsageLog`.
- Semantic memory indexing and retrieval.
- Persistent AI-generated creator insights.

The modular AI service architecture allows specialised modules to use structured outputs and creator-specific context.

---

## ☁️ Google Cloud Run Deployment

CreatorMind AI uses a single-container deployment architecture.

The multi-stage Docker build:

1. Builds the React frontend using Node.js 22.
2. Prepares the Python backend using Python 3.13.
3. Includes FFmpeg for media inspection.
4. Packages the built frontend and FastAPI backend together.
5. Serves the frontend and backend through one Cloud Run service.

### Step 1: Build & Deploy

Using Google Cloud Build:

```bash
gcloud builds submit --config cloudbuild.yaml .
```

### Step 2: Configure Environment Variables

Configure the following variables and secrets in Cloud Run:

| Variable | Description |
|---|---|
| `ENVIRONMENT` | Set to `production` |
| `GEMINI_API_KEY` | Google Gemini API key |
| `GEMINI_MODEL` | Gemini generation model |
| `GEMINI_EMBEDDING_MODEL` | Embedding model |
| `GOOGLE_CLIENT_ID` | Google OAuth client ID |
| `GOOGLE_CLIENT_SECRET` | Google OAuth client secret |
| `GOOGLE_REDIRECT_URI` | Production OAuth callback |
| `FRONTEND_URL` | Production application URL |
| `DATABASE_URL` | PostgreSQL connection string |
| `SESSION_SECRET` | Secure session signing secret |
| `ENCRYPTION_KEY` | Fernet encryption key |

For production, use Google Secret Manager for sensitive credentials.

Example production configuration:

```env
ENVIRONMENT=production

GEMINI_MODEL=gemini-2.5-flash

GOOGLE_REDIRECT_URI=https://<your-service-url>/api/auth/google/callback

FRONTEND_URL=https://<your-service-url>

DATABASE_URL=postgresql+psycopg://<credentials>
```

### Step 3: Verify Deployment

Check the backend health endpoint:

```http
GET /api/health
```

Expected successful response:

```http
200 OK
```

The root endpoint `/` serves the built React application.

---

## 🧪 Testing & Verification

The project underwent backend testing, frontend compilation, and local server smoke checks.

### Backend Tests

**Framework:** Pytest

<details>
<summary>Test coverage</summary>

- Encryption and credential security.
- Password hashing.
- Authentication cookies.
- OAuth configuration and 503 guards.
- User-level data isolation.
- Demo Mode separation.
- Gemini API availability guards.
- Mocked Gemini content repurposing.
- Digital Twin persistence.

</details>

<details>
<summary>Test results</summary>

```text
5 passed
```

</details>

### Frontend Build

**Command:**

```bash
tsc -b && vite build
```

**Result:** Passed with 0 errors.

Build output:

```text
frontend/dist
```

### Local Server Smoke Test

The FastAPI server was launched locally using:

```bash
uvicorn app.main:app --port 8080
```

Verified endpoints:

| Endpoint | Result |
|---|---|
| `GET /api/health` | 200 OK |
| `GET /` | 200 OK |

Both the backend health endpoint and built React frontend were successfully served locally.

---

## ⚠️ Deployment Status & Limitations

The following infrastructure and live credentials were unavailable in the local development environment:

- Docker
- Google Cloud CLI (`gcloud`)
- PostgreSQL CLI (`psql`)
- FFmpeg
- Live Gemini API key
- Google OAuth Client ID and Client Secret

Consequently, the following were not executed in that environment:

- Live Google OAuth authentication.
- Live Gemini API generation.
- Live YouTube account synchronisation.
- Cloud Run deployment.
- Production PostgreSQL connectivity.

The application was verified through local backend tests, frontend builds, and server smoke checks.

To enable live integrations, configure the required credentials in `.env` and follow the setup and deployment instructions above.

---

## 🛣️ Project Vision

CreatorMind AI aims to move beyond traditional content analytics.

Instead of simply showing creators what happened to their videos, it helps them understand:

- Why their content may be performing a certain way.
- What their audience responds to.
- Which emerging trends match their niche.
- Where their content opportunities exist.
- How they can improve their next piece of content.
- How their creative identity can be preserved across AI-generated workflows.

**The goal is to turn creator data into creator intelligence.**

---

## 👨‍💻 Built With

- React
- TypeScript
- Python
- FastAPI
- PostgreSQL
- pgvector
- Google Gemini
- YouTube Data API
- YouTube Analytics API
- Google OAuth 2.0
- Docker
- Google Cloud Run

---

<p align="center">

  **CreatorMind AI**

  *Create smarter. Understand deeper. Grow strategically.*

</p>
