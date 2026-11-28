# Database

The application creates its tables automatically on first backend startup.

Default local database: SQLite file `backend/verdistock_x.db`.

For PostgreSQL, set `DATABASE_URL` in `backend/.env`:
`postgresql+psycopg://postgres:password@localhost:5432/verdistock_x`

Core tables: products, suppliers, missions, agent_activities, approvals, audit_logs.
The schema can be extended as the project grows.
