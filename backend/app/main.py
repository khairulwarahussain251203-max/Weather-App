import json
import os
from contextlib import asynccontextmanager
from datetime import date
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, Response
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .export_utils import export_csv, export_json, export_markdown, export_pdf, export_xml
from .models import WeatherRecord
from .schemas import EnrichmentOut, WeatherCreate, WeatherRecordOut, WeatherUpdate
from .services.enrichment import build_enrichment, fallback_enrichment
from .services.geocode import reverse_geocode, search_location
from .services.weather_api import build_range_temperatures, fetch_current_and_forecast
from .validation import validate_date_range

_DEFAULT_CORS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="PM Accelerator Weather API",
    description="Backend for technical assessment: weather, CRUD, exports, enrichment.",
    version="1.0.0",
    lifespan=lifespan,
)

_cors = os.environ.get("WEATHER_CORS_ORIGINS")
allow_origins = (
    [o.strip() for o in _cors.split(",") if o.strip()] if _cors else _DEFAULT_CORS
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _record_to_out(r: WeatherRecord) -> WeatherRecordOut:
    temps = json.loads(r.temperatures_json)
    return WeatherRecordOut(
        id=r.id,
        location_input=r.location_input,
        resolved_display_name=r.resolved_display_name,
        latitude=r.latitude,
        longitude=r.longitude,
        country_code=r.country_code,
        date_start=r.date_start,
        date_end=r.date_end,
        temperatures=temps,
        notes=r.notes,
        created_at=r.created_at,
        updated_at=r.updated_at,
    )


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/weather/resolve")
async def resolve_location(q: str = Query(..., min_length=1)):
    geo = await search_location(q)
    if not geo:
        raise HTTPException(status_code=404, detail="Location not found. Try another spelling.")
    return geo.model_dump()


@app.get("/api/weather/reverse")
async def reverse(lat: float = Query(...), lon: float = Query(...)):
    geo = await reverse_geocode(lat, lon)
    if not geo:
        raise HTTPException(status_code=404, detail="Could not resolve coordinates.")
    return geo.model_dump()


@app.get("/api/weather/current-forecast", response_model=dict[str, Any])
async def current_forecast(
    q: str | None = None,
    lat: float | None = None,
    lon: float | None = None,
):
    """
    Current weather + 5-day forecast. Pass either q=place name or lat,lon.
    """
    try:
        if lat is not None and lon is not None:
            geo = await reverse_geocode(lat, lon)
            label = geo.name if geo else f"{lat:.4f}, {lon:.4f}"
            llat, llon = lat, lon
        elif q:
            geo = await search_location(q)
            if not geo:
                raise HTTPException(
                    status_code=404,
                    detail="City or place not found. Check spelling or try a nearby city.",
                )
            label = geo.name
            llat, llon = geo.latitude, geo.longitude
        else:
            raise HTTPException(
                status_code=400,
                detail="Provide either q (location) or both lat and lon.",
            )
        current, forecast = await fetch_current_and_forecast(llat, llon, label)
        return {
            "current": current.model_dump(),
            "forecast": forecast.model_dump(),
            "latitude": llat,
            "longitude": llon,
            "location_label": label,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"Weather service unavailable. Try again later. ({e!s})",
        ) from e


@app.get("/api/enrichment", response_model=EnrichmentOut)
async def enrichment(
    lat: float = Query(...),
    lon: float = Query(...),
    label: str = Query(..., min_length=1),
):
    try:
        return await build_enrichment(lat, lon, label)
    except Exception:
        return fallback_enrichment(lat, lon, label)


@app.post("/api/records", response_model=WeatherRecordOut)
async def create_record(body: WeatherCreate, db: Session = Depends(get_db)):
    try:
        validate_date_range(body.date_start, body.date_end)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    geo = await search_location(body.location_input)
    if not geo:
        raise HTTPException(
            status_code=400,
            detail="Location could not be resolved. Enter a valid city, landmark, or postal area.",
        )

    try:
        temps = await build_range_temperatures(
            geo.latitude, geo.longitude, body.date_start, body.date_end
        )
    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"Could not fetch temperatures for that range: {e!s}",
        ) from e

    if not temps:
        raise HTTPException(
            status_code=400,
            detail="No temperature data for the selected range (check dates vs. forecast horizon).",
        )

    rec = WeatherRecord(
        location_input=body.location_input.strip(),
        resolved_display_name=geo.name,
        latitude=geo.latitude,
        longitude=geo.longitude,
        country_code=geo.country_code,
        date_start=body.date_start,
        date_end=body.date_end,
        temperatures_json=json.dumps(temps),
        notes=body.notes,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return _record_to_out(rec)


@app.get("/api/records", response_model=list[WeatherRecordOut])
def list_records(db: Session = Depends(get_db)):
    rows = db.query(WeatherRecord).order_by(WeatherRecord.id.desc()).all()
    return [_record_to_out(r) for r in rows]


@app.get("/api/records/{record_id}", response_model=WeatherRecordOut)
def get_record(record_id: int, db: Session = Depends(get_db)):
    r = db.query(WeatherRecord).filter(WeatherRecord.id == record_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Record not found.")
    return _record_to_out(r)


@app.patch("/api/records/{record_id}", response_model=WeatherRecordOut)
async def update_record(
    record_id: int, body: WeatherUpdate, db: Session = Depends(get_db)
):
    r = db.query(WeatherRecord).filter(WeatherRecord.id == record_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Record not found.")

    new_loc = body.location_input if body.location_input is not None else r.location_input
    new_start = body.date_start if body.date_start is not None else r.date_start
    new_end = body.date_end if body.date_end is not None else r.date_end

    try:
        validate_date_range(new_start, new_end)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    geo_name = r.resolved_display_name
    lat, lon = r.latitude, r.longitude
    cc = r.country_code

    if body.location_input is not None:
        geo = await search_location(body.location_input)
        if not geo:
            raise HTTPException(
                status_code=400,
                detail="Updated location could not be resolved.",
            )
        geo_name = geo.name
        lat, lon = geo.latitude, geo.longitude
        cc = geo.country_code
        r.location_input = body.location_input.strip()

    r.resolved_display_name = geo_name
    r.latitude = lat
    r.longitude = lon
    r.country_code = cc
    r.date_start = new_start
    r.date_end = new_end

    if body.notes is not None:
        r.notes = body.notes

    need_refetch = (
        body.location_input is not None
        or body.date_start is not None
        or body.date_end is not None
    )
    if need_refetch:
        try:
            temps = await build_range_temperatures(lat, lon, new_start, new_end)
        except Exception as e:
            raise HTTPException(
                status_code=502,
                detail=f"Could not refresh temperatures: {e!s}",
            ) from e
        if not temps:
            raise HTTPException(status_code=400, detail="No temperature data after update.")
        r.temperatures_json = json.dumps(temps)

    db.commit()
    db.refresh(r)
    return _record_to_out(r)


@app.delete("/api/records/{record_id}")
def delete_record(record_id: int, db: Session = Depends(get_db)):
    r = db.query(WeatherRecord).filter(WeatherRecord.id == record_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Record not found.")
    db.delete(r)
    db.commit()
    return {"deleted": True, "id": record_id}


@app.get("/api/export")
def export_data(
    format: str = Query("json", pattern="^(json|csv|xml|markdown|pdf)$"),
    db: Session = Depends(get_db),
):
    fmt = format.lower()
    if fmt == "json":
        return Response(
            content=export_json(db),
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="weather_export.json"'},
        )
    if fmt == "csv":
        return PlainTextResponse(
            content=export_csv(db),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="weather_export.csv"'},
        )
    if fmt == "xml":
        return PlainTextResponse(
            content=export_xml(db),
            media_type="application/xml",
            headers={"Content-Disposition": 'attachment; filename="weather_export.xml"'},
        )
    if fmt == "markdown":
        return PlainTextResponse(
            content=export_markdown(db),
            media_type="text/markdown",
            headers={"Content-Disposition": 'attachment; filename="weather_export.md"'},
        )
    pdf_bytes = export_pdf(db)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="weather_export.pdf"'},
    )
