# Smart College Automation Dashboard

Investor-ready prototype for AI + IoT classroom automation:

- YOLO-based zone detection (4 classroom zones)
- Zone-wise Fan + Light control through ESP8266 HTTP endpoints
- Modern SaaS dashboard (Next.js + Tailwind + charts)
- FastAPI backend with auth, analytics, reports, uploads, and WebSocket live updates

## Monorepo Structure

- `frontend/` Next.js 14 dashboard
- `backend/` FastAPI API + DB + IoT bridge
- `docker/` Docker Compose for full stack
- `docs/` Architecture notes

## Features

- Overview KPIs:
  - Total energy saved (kWh)
  - Total cost saved (INR)
  - Active zones
  - Current student count
  - System and ESP status
- Live classroom page:
  - Zone cards with fan/light states
  - Manual override and ON/OFF toggles
  - Overlay-based prototype classroom view
- Analytics page:
  - Daily line chart
  - Weekly bar chart
  - Monthly area trend
  - Zone distribution pie chart
  - Heatmap-style activity grid
- Reports:
  - CSV download
  - PDF summary download
- Input:
  - Drag-and-drop image/video upload
  - Backend processing + dashboard update
- Extra:
  - Login page (simple auth)
  - WebSocket live updates
  - Activity logs
  - Dark/light theme toggle
  - Glassmorphism UI

## Backend Setup (FastAPI)

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API base: `http://localhost:8000/api`

Default admin:

- Username: `admin`
- Password: `admin123`

## Frontend Setup (Next.js)

```bash
cd frontend
npm install
copy .env.example .env.local
npm run dev
```

Dashboard URL: `http://localhost:3000`

## Docker Setup

```bash
cd docker
docker compose up --build
```

Services:

- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8000`
- PostgreSQL: `localhost:5432`

## API Endpoints

- `POST /api/auth/login`
- `POST /api/upload`
- `GET /api/analytics`
- `GET /api/zones`
- `POST /api/manual-control`
- `GET /api/reports/csv`
- `GET /api/reports/pdf`
- `GET /api/overview`
- `GET /api/activity`
- `WS /ws/live`

## Energy Logic

Per zone:

- Fan: 75W
- Light: 40W
- Total: 115W

Hourly savings are estimated when zone devices are OFF:

- `saved_kWh = off_zones * 115 / 1000`
- `saved_cost = saved_kWh * 8 INR`

## Notes

- Current upload detection is prototype-mode deterministic mock logic in `backend/app/services/detector.py`.
- Replace detector service with your real YOLO inference pipeline when moving to production.
- ESP light endpoints are attempted as `/light{zone}_on|off`. Update firmware if needed.
