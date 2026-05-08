const api = async <T>(path: string, init?: RequestInit): Promise<T> => {
  const res = await fetch(path, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const j = await res.json();
      if (j?.detail) detail = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail);
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  if (res.status === 204) return undefined as T;
  const ct = res.headers.get("content-type") || "";
  if (ct.includes("application/json")) return (await res.json()) as T;
  return (await res.text()) as T;
};

export type GeocodeResult = {
  name: string;
  latitude: number;
  longitude: number;
  country_code?: string | null;
};

export type CurrentWeather = {
  latitude: number;
  longitude: number;
  location_label: string;
  temperature_c: number | null;
  relative_humidity: number | null;
  wind_speed_kmh: number | null;
  weather_code: number | null;
  is_day: number | null;
};

export type ForecastDay = {
  date: string;
  temp_max_c: number | null;
  temp_min_c: number | null;
  weather_code: number | null;
  precip_probability: number | null;
};

export type WeatherBundle = {
  current: CurrentWeather;
  forecast: { days: ForecastDay[] };
  latitude: number;
  longitude: number;
  location_label: string;
};

export type Enrichment = {
  youtube_search_url: string;
  youtube_embed_url: string | null;
  map_lat: number;
  map_lon: number;
  map_osm_url: string;
  wikipedia_summary: string | null;
  wikipedia_url: string | null;
};

export type WeatherRecord = {
  id: number;
  location_input: string;
  resolved_display_name: string;
  latitude: number;
  longitude: number;
  country_code: string | null;
  date_start: string;
  date_end: string;
  temperatures: { date: string; temp_min_c?: number | null; temp_max_c?: number | null }[];
  notes: string | null;
  created_at: string;
  updated_at: string;
};

export const fetchCurrentForecast = (q: string) =>
  api<WeatherBundle>(`/api/weather/current-forecast?q=${encodeURIComponent(q)}`);

export const fetchCurrentForecastByCoords = (lat: number, lon: number) =>
  api<WeatherBundle>(`/api/weather/current-forecast?lat=${lat}&lon=${lon}`);

export const fetchEnrichment = (lat: number, lon: number, label: string) =>
  api<Enrichment>(
    `/api/enrichment?lat=${lat}&lon=${lon}&label=${encodeURIComponent(label)}`
  );

export const createRecord = (body: {
  location_input: string;
  date_start: string;
  date_end: string;
  notes?: string | null;
}) => api<WeatherRecord>("/api/records", { method: "POST", body: JSON.stringify(body) });

export const listRecords = () => api<WeatherRecord[]>("/api/records");

export const updateRecord = (
  id: number,
  body: Partial<{
    location_input: string;
    date_start: string;
    date_end: string;
    notes: string | null;
  }>
) => api<WeatherRecord>(`/api/records/${id}`, { method: "PATCH", body: JSON.stringify(body) });

export const deleteRecord = (id: number) =>
  api<{ deleted: boolean; id: number }>(`/api/records/${id}`, { method: "DELETE" });

export const exportUrl = (format: "json" | "csv" | "xml" | "markdown" | "pdf") =>
  `/api/export?format=${format}`;
