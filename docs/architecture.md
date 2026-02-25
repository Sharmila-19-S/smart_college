# Architecture

- frontend: Next.js 14 + Tailwind + Recharts + Lucide
- backend: FastAPI + SQLAlchemy + WebSocket
- storage: SQLite (default) or PostgreSQL (docker compose)
- iot bridge: backend triggers ESP8266 HTTP endpoints

## Data Flow

1. User uploads image/video from dashboard input page.
2. Backend processes file using prototype detector service.
3. Zone states update in DB.
4. Fan/light commands are sent to ESP endpoints.
5. WebSocket pushes updates to frontend.
6. Charts and overview metrics refresh automatically.
