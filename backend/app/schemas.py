from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator


class GeocodeResult(BaseModel):
    name: str
    latitude: float
    longitude: float
    country_code: str | None = None
    admin1: str | None = None


class DailyTemp(BaseModel):
    date: str
    temp_min_c: float | None = None
    temp_max_c: float | None = None


class WeatherCreate(BaseModel):
    location_input: str = Field(..., min_length=1, max_length=500)
    date_start: date
    date_end: date
    notes: str | None = Field(None, max_length=2000)

    @field_validator("date_end")
    @classmethod
    def end_after_start(cls, v: date, info):
        start = info.data.get("date_start")
        if start and v < start:
            raise ValueError("date_end must be on or after date_start")
        return v


class WeatherUpdate(BaseModel):
    location_input: str | None = Field(None, min_length=1, max_length=500)
    date_start: date | None = None
    date_end: date | None = None
    notes: str | None = Field(None, max_length=2000)


class WeatherRecordOut(BaseModel):
    id: int
    location_input: str
    resolved_display_name: str
    latitude: float
    longitude: float
    country_code: str | None
    date_start: date
    date_end: date
    temperatures: list[dict[str, Any]]
    notes: str | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CurrentWeatherOut(BaseModel):
    latitude: float
    longitude: float
    location_label: str
    temperature_c: float | None
    relative_humidity: int | None
    wind_speed_kmh: float | None
    weather_code: int | None
    is_day: int | None


class ForecastDayOut(BaseModel):
    date: str
    temp_max_c: float | None
    temp_min_c: float | None
    weather_code: int | None
    precip_probability: int | None


class ForecastOut(BaseModel):
    days: list[ForecastDayOut]


class EnrichmentOut(BaseModel):
    youtube_search_url: str
    youtube_embed_url: str | None = None
    map_lat: float
    map_lon: float
    map_osm_url: str
    wikipedia_summary: str | None = None
    wikipedia_url: str | None = None
