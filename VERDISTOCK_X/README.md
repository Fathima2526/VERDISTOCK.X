# VERDISTOCK X — Autonomous Multi-Agent Inventory Intelligence

A local-first full-stack starter project with a React/Vite frontend, FastAPI backend,
SQLAlchemy database models, a seven-role agent workflow, approval-gated execution,
and an optional Ollama connection.

## Important implementation notes

- The project defaults to SQLite so it can start without installing PostgreSQL.
- A PostgreSQL connection can be enabled by setting `DATABASE_URL` in `backend/.env`.
- The agent workflow has seven separate specialist stages and uses LangGraph when installed.
  The specialist analyses use actual seeded database data and deterministic calculations.
- Ollama is optional and is used only to improve the final natural-language mission summary.
  If it is unavailable, the system clearly uses a rule-based summary fallback.
- Supplier alternatives and sample supplier responses are demonstration data, not live supplier APIs.
- Purchase orders are created as drafts and require approval before stock is changed.
- This is a functional development starter, not a production-certified ERP. Review security,
  permissions, backups, and deployment configuration before real business use.

## Requirements

- Windows 10/11
- Python 3.11+ (Python 3.13 is suitable)
- Node.js LTS
- Optional: PostgreSQL
- Optional: Ollama

## 1. Start the backend (PowerShell)

```powershell
cd VERDISTOCK_X\backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

API docs: http://127.0.0.1:8000/docs

The first startup creates SQLite tables and inserts sample products, suppliers, and sales.

## 2. Start the frontend (open a second terminal)

```powershell
cd VERDISTOCK_X\frontend
npm install
npm run dev
```

Open the Vite URL shown in the terminal (normally http://localhost:5173).

## 3. Optional PostgreSQL setup

Create a PostgreSQL database named `verdistock_x`, then edit `backend/.env`:

```env
DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/verdistock_x
```

Install requirements again if needed. Restart the backend. The application creates tables
automatically for this starter; Alembic migration scaffolding is included for future evolution.

## 4. Optional Ollama setup

Install Ollama, then in another terminal run:

```powershell
ollama pull llama3.2:3b
```

Set in `backend/.env`:

```env
OLLAMA_ENABLED=true
OLLAMA_MODEL=llama3.2:3b
OLLAMA_BASE_URL=http://localhost:11434
```

Restart backend. If Ollama is not reachable, the mission still runs using the transparent
rule-based summary fallback.

## 5. Try the supplier crisis demo

1. Open Command Center.
2. Select **Run Supplier Crisis Mission**.
3. Watch the seven specialist stages complete.
4. Open Approvals and approve the generated purchase order.
5. The approved action updates the stock quantities and is recorded in the audit log.

## API overview

- `GET /api/health`
- `GET /api/dashboard/overview`
- `GET /api/products`
- `GET /api/suppliers`
- `GET /api/missions`
- `POST /api/missions/supplier-crisis`
- `GET /api/missions/{mission_id}`
- `GET /api/approvals`
- `POST /api/approvals/{approval_id}/approve`
- `POST /api/approvals/{approval_id}/reject`
- `GET /api/agent-activity`
- `GET /api/audit-logs`
- `WS /ws/activity`

## Project layout

```text
VERDISTOCK_X/
  frontend/       React + Vite + TypeScript UI
  backend/        FastAPI, agents, SQLAlchemy models and APIs
  database/       Database notes and schema overview
  docs/           Architecture notes
```
