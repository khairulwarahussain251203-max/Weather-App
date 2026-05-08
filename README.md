# PM Accelerator — Weather Technical Assessment (Full Stack)

**Author:** Replace `Your Name` in `frontend/src/config.ts` before submitting.  
**Completed:** Tech Assessment **#1** (frontend) and **#2** (backend).

This folder is a self-contained full-stack weather app: **React (Vite)** + **FastAPI** + **SQLite**. It uses **real-time APIs** (no static weather data):

- **Open-Meteo** — geocoding, current weather, 5-day forecast, historical archive (no API key).
- **OpenStreetMap** — map tiles in the UI and deep links (`/api/enrichment`).
- **Wikipedia** (REST + MediaWiki search) — short article summary for the place.
- **YouTube** — search link always; optional **embedded** first result if you set `YOUTUBE_DATA_API_KEY` (YouTube Data API v3).
- **Nominatim** — reverse geocoding for browser GPS coordinates.

## PM Accelerator (company blurb)

Product Manager Accelerator helps aspiring and experienced PMs by providing industry-leading tools, education, and access to product leaders—especially around **AI product management**.  
**LinkedIn:** [Product Manager Accelerator](https://www.linkedin.com/company/product-manager-accelerator)

## Features vs. rubric

| Requirement | How it is met |
|-------------|----------------|
| Location input (zip, city, landmark, coords) | Text search via Open-Meteo geocoding; **Use my location** uses the browser + Nominatim reverse geocode. |
| Current weather + useful details | Temperature, humidity, wind (km/h), WMO weather code → icons. |
| 5-day forecast | Horizontal responsive grid of daily min/max, icons, rain chance. |
| Responsive / multi-device | Fluid layout, `clamp()` typography, wrapping flex/grid, scrollable table, mobile-friendly stack. |
| Error handling | Unknown place, geolocation denied, API failures — user-visible messages (frontend + HTTP errors from backend). |
| CRUD + DB | SQLite via SQLAlchemy: create (location + **validated** date range + fetched temps), read list, update (re-validates + refetches), delete. |
| Extra APIs | Wikipedia + YouTube (+ optional embed) + OSM map / Leaflet. |
| Export | `GET /api/export?format=` **`json` \| `csv` \| `xml` \| `markdown` \| `pdf`**. |
| Non-obvious user value | “Travel & planning cues” (wind, rain, ice, UV/humidity note). |

## Prerequisites

- **Python 3.10+**
- **Node.js 18+** and **npm** (for the frontend)

## Quick start (Windows PowerShell)

From `pm-accelerator-weather-assessment`:

**Terminal 1 — API (default port 8080, avoids clashes with other tools using 8000):**

```powershell
cd pm-accelerator-weather-assessment\scripts
.\start-backend.ps1
```

Optional port: `.\start-backend.ps1 -Port 8000`

**Terminal 2 — UI:**

```powershell
cd pm-accelerator-weather-assessment\frontend
npm install
cd ..\scripts
.\start-frontend.ps1
```

`start-frontend.ps1` sets `WEATHER_API_URL` to match the default API (`http://127.0.0.1:8080`). If you change the API port, pass the same origin, e.g. `.\start-frontend.ps1 -ApiOrigin "http://127.0.0.1:9000"`.

Open **http://127.0.0.1:5173**.

## Backend setup (manual)

```powershell
cd pm-accelerator-weather-assessment\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8080
```

Optional — embedded YouTube (first search result):

```powershell
$env:YOUTUBE_DATA_API_KEY = "your-youtube-data-api-key"
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8080
```

**CORS:** to allow another dev origin, set `WEATHER_CORS_ORIGINS` (comma-separated), e.g. `http://localhost:5174,http://127.0.0.1:5174`.

**Wikipedia:** Wikimedia expects a descriptive `User-Agent` with a contact URL. The backend sets one by default; for a public deployment you can override **`WIKIPEDIA_CONTACT_URL`** (e.g. your repo homepage).

SQLite file: `backend/weather_assessment.db` (created on first run).

## Frontend setup (manual)

```powershell
cd pm-accelerator-weather-assessment\frontend
npm install
$env:WEATHER_API_URL = "http://127.0.0.1:8080"
npm run dev
```

The Vite dev server **proxies** `/api` to `WEATHER_API_URL` (default **`http://127.0.0.1:8080`**). Run the backend first.

### Port 8000 already in use?

If another project (e.g. a class lab) needs **8000**, keep this app on **8080** (defaults above). To run this API on **8000** instead, start uvicorn with `--port 8000` and set `WEATHER_API_URL` to `http://127.0.0.1:8000` before `npm run dev`.

Production build:

```powershell
npm run build
npm run preview
```

## API quick reference

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/health` | Liveness |
| GET | `/api/weather/current-forecast?q=` or `?lat=&lon=` | Current + 5-day |
| GET | `/api/enrichment?lat=&lon=&label=` | YouTube/Wiki/OSM links (+ optional embed) |
| POST | `/api/records` | Create saved range (body: `location_input`, `date_start`, `date_end`, optional `notes`) |
| GET | `/api/records` | List |
| PATCH | `/api/records/{id}` | Update |
| DELETE | `/api/records/{id}` | Delete |
| GET | `/api/export?format=json\|csv\|xml\|markdown\|pdf` | Export all records |

## Submission checklist (per employer instructions)

- [ ] Set GitHub repo **public** or invite `community@pmaccelerator.io` and `hr@pmaccelerator.io` on a private repo.
- [ ] Replace **Your Name** in `frontend/src/config.ts`.
- [ ] Record a **1–2 min demo** (UI + brief code walkthrough) and add the URL to your form submission.
- [ ] Confirm `requirements.txt` (backend) and `package.json` (frontend) are present for reproducible installs.

## Google Maps note

The assessment mentions Google Maps. This project uses **OpenStreetMap** data (no key) to meet the “map for the location” requirement. Swapping the Leaflet tile URL or adding a Google Maps JavaScript embed is straightforward if you obtain a Maps API key.

## More public APIs (reference)

The employer points to curated lists such as [Public APIs for developers (freeCodeCamp)](https://www.freecodecamp.org/news/public-apis-for-developers/) for additional integrations beyond what is wired here.
