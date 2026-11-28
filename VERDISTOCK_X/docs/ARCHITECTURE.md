# VERDISTOCK X architecture

React/Vite frontend -> FastAPI REST API and WebSocket -> SQLAlchemy -> SQLite or PostgreSQL.

The supplier-crisis workflow has seven specialist stages:
1. Central Orchestrator
2. Demand Intelligence
3. Risk Detection
4. Supplier Intelligence
5. Inventory Optimization
6. Autonomous Execution (draft preparation only before approval)
7. Verification & Learning

The LangGraph state graph is compiled and invoked when LangGraph is installed.
The specialist service then performs calculations against database records and writes
agent activity evidence. The optional Ollama integration rewrites a concise summary;
it is not required for core operation.

Sensitive inventory updates are approval-gated. Supplier records are seeded demo data.
