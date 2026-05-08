from datetime import date, timedelta

import httpx

from ..schemas import CurrentWeatherOut, DailyTemp, ForecastDayOut, ForecastOut


async def fetch_current_and_forecast(lat: float, lon: float, location_label: str):
    """Current conditions + 5-day daily forecast from Open-Meteo (no API key)."""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": [
            "temperature_2m",
            "relative_humidity_2m",
            "weather_code",
            "wind_speed_10m",
            "is_day",
        ],
        "daily": [
            "weather_code",
            "temperature_2m_max",
            "temperature_2m_min",
            "precipitation_probability_max",
        ],
        "forecast_days": 5,
        "wind_speed_unit": "kmh",
        "timezone": "auto",
    }
    async with httpx.AsyncClient(timeout=25.0) as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        data = r.json()

    cur = data.get("current") or {}
    current = CurrentWeatherOut(
        latitude=lat,
        longitude=lon,
        location_label=location_label,
        temperature_c=cur.get("temperature_2m"),
        relative_humidity=cur.get("relative_humidity_2m"),
        wind_speed_kmh=cur.get("wind_speed_10m"),
        weather_code=cur.get("weather_code"),
        is_day=cur.get("is_day"),
    )

    daily = data.get("daily") or {}
    times = daily.get("time") or []
    days: list[ForecastDayOut] = []
    for i, d in enumerate(times):
        days.append(
            ForecastDayOut(
                date=d,
                temp_max_c=(daily.get("temperature_2m_max") or [None] * len(times))[i],
                temp_min_c=(daily.get("temperature_2m_min") or [None] * len(times))[i],
                weather_code=(daily.get("weather_code") or [None] * len(times))[i],
                precip_probability=(
                    daily.get("precipitation_probability_max") or [None] * len(times)
                )[i],
            )
        )
    return current, ForecastOut(days=days)


async def fetch_temperature_series(
    lat: float, lon: float, start: date, end: date
) -> list[DailyTemp]:
    """
    Historical daily min/max for past ranges (Open-Meteo Archive).
    For recent/future overlap, caller may merge with forecast; this function
    only calls the archive API (past dates).
    """
    today = date.today()
    # Archive typically available through yesterday
    archive_end = min(end, today - timedelta(days=1))
    if start > archive_end:
        return []

    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start.isoformat(),
        "end_date": archive_end.isoformat(),
        "daily": ["temperature_2m_max", "temperature_2m_min"],
        "timezone": "auto",
    }
    async with httpx.AsyncClient(timeout=40.0) as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        data = r.json()

    daily = data.get("daily") or {}
    times = daily.get("time") or []
    tmax = daily.get("temperature_2m_max") or []
    tmin = daily.get("temperature_2m_min") or []
    out: list[DailyTemp] = []
    for i, d in enumerate(times):
        out.append(
            DailyTemp(
                date=d,
                temp_max_c=tmax[i] if i < len(tmax) else None,
                temp_min_c=tmin[i] if i < len(tmin) else None,
            )
        )
    return out


async def fetch_forecast_daily_range(
    lat: float, lon: float, start: date, end: date
) -> list[DailyTemp]:
    """Daily min/max from forecast API for dates that fall in the forecast window."""
    today = date.today()
    if end < today:
        return []

    url = "https://api.open-meteo.com/v1/forecast"
    # Request enough days to cover start..end from today
    horizon = (end - today).days + 1
    days_req = max(16, min(horizon + 7, 16))
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": ["temperature_2m_max", "temperature_2m_min"],
        "forecast_days": days_req,
        "timezone": "auto",
    }
    async with httpx.AsyncClient(timeout=25.0) as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        data = r.json()

    daily = data.get("daily") or {}
    times = daily.get("time") or []
    tmax = daily.get("temperature_2m_max") or []
    tmin = daily.get("temperature_2m_min") or []
    out: list[DailyTemp] = []
    for i, dstr in enumerate(times):
        d = date.fromisoformat(dstr)
        if start <= d <= end:
            out.append(
                DailyTemp(
                    date=dstr,
                    temp_max_c=tmax[i] if i < len(tmax) else None,
                    temp_min_c=tmin[i] if i < len(tmin) else None,
                )
            )
    return out


async def build_range_temperatures(lat: float, lon: float, start: date, end: date):
    """Merge archive + forecast for a full date range."""
    today = date.today()
    series: dict[str, DailyTemp] = {}

    if start <= today - timedelta(days=1):
        hist_end = min(end, today - timedelta(days=1))
        for row in await fetch_temperature_series(lat, lon, start, hist_end):
            series[row.date] = row

    if end >= today:
        f_start = max(start, today)
        for row in await fetch_forecast_daily_range(lat, lon, f_start, end):
            series[row.date] = row

    # Today: prefer forecast if archive missing same day
    ordered = sorted(series.keys())
    return [series[k].model_dump() for k in ordered]
