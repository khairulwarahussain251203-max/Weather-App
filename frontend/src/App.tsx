import { useCallback, useEffect, useState } from "react";
import {
  createRecord,
  deleteRecord,
  exportUrl,
  fetchCurrentForecast,
  fetchCurrentForecastByCoords,
  fetchEnrichment,
  listRecords,
  updateRecord,
  type Enrichment,
  type WeatherBundle,
  type WeatherRecord,
} from "./api";
import {
  DEVELOPER_NAME,
  PM_ACCELERATOR_DESCRIPTION,
  PM_ACCELERATOR_LINKEDIN,
} from "./config";
import { MapPreview } from "./MapPreview";
import { travelTips, wmoIcon } from "./weatherCodes";
import "./App.css";

function parseCoordinateQuery(raw: string): { lat: number; lon: number } | null {
  const q = raw.trim();
  if (!q) return null;

  // Accept formats like:
  // "40.7128,-74.0060"
  // "40.7128, -74.0060"
  // "lat: 40.7128, lon: -74.0060"
  const re =
    /^(?:lat(?:itude)?\s*[:=]\s*)?([+-]?\d+(?:\.\d+)?)\s*,\s*(?:lon(?:gitude)?\s*[:=]\s*)?([+-]?\d+(?:\.\d+)?)$/i;
  const m = q.match(re);
  if (!m) return null;

  const lat = Number(m[1]);
  const lon = Number(m[2]);
  if (!Number.isFinite(lat) || !Number.isFinite(lon)) return null;
  if (lat < -90 || lat > 90 || lon < -180 || lon > 180) return null;
  return { lat, lon };
}

function LinkedInLogo({ className }: { className?: string }) {
  return (
    <svg
      className={className}
      viewBox="0 0 24 24"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden
      focusable="false"
    >
      <path
        fill="currentColor"
        d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C23.999.774 23.2 0 22.222 0h.003z"
      />
    </svg>
  );
}

export default function App() {
  const [query, setQuery] = useState("London");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<WeatherBundle | null>(null);
  const [enrich, setEnrich] = useState<Enrichment | null>(null);
  const [enrichmentNotice, setEnrichmentNotice] = useState<string | null>(null);

  const [records, setRecords] = useState<WeatherRecord[]>([]);
  const [crudLocation, setCrudLocation] = useState("");
  const [dateStart, setDateStart] = useState(() => new Date().toISOString().slice(0, 10));
  const [dateEnd, setDateEnd] = useState(() => new Date().toISOString().slice(0, 10));
  const [notes, setNotes] = useState("");
  const [editingId, setEditingId] = useState<number | null>(null);

  const loadRecords = useCallback(async () => {
    try {
      setRecords(await listRecords());
    } catch (e) {
      console.error(e);
    }
  }, []);

  useEffect(() => {
    void loadRecords();
  }, [loadRecords]);

  const runSearch = async (q: string) => {
    setError(null);
    setEnrichmentNotice(null);
    setLoading(true);
    setData(null);
    setEnrich(null);
    try {
      const parsed = parseCoordinateQuery(q);
      const bundle = parsed
        ? await fetchCurrentForecastByCoords(parsed.lat, parsed.lon)
        : await fetchCurrentForecast(q);
      setData(bundle);
      try {
        const en = await fetchEnrichment(
          bundle.latitude,
          bundle.longitude,
          bundle.location_label
        );
        setEnrich(en);
      } catch {
        setEnrichmentNotice(
          "Could not load map extras (network or server). Weather and forecast above are still valid."
        );
        setEnrich(null);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed.");
    } finally {
      setLoading(false);
    }
  };

  const useMyLocation = () => {
    setError(null);
    setEnrichmentNotice(null);
    if (!navigator.geolocation) {
      setError("Geolocation is not supported in this browser.");
      return;
    }
    setLoading(true);
    setData(null);
    setEnrich(null);
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        try {
          const bundle = await fetchCurrentForecastByCoords(
            pos.coords.latitude,
            pos.coords.longitude
          );
          setData(bundle);
          setQuery(bundle.location_label);
          try {
            const en = await fetchEnrichment(
              bundle.latitude,
              bundle.longitude,
              bundle.location_label
            );
            setEnrich(en);
          } catch {
            setEnrichmentNotice("Extras could not be loaded; weather and forecast still work.");
            setEnrich(null);
          }
        } catch (e) {
          setError(e instanceof Error ? e.message : "Could not load weather for your location.");
        } finally {
          setLoading(false);
        }
      },
      (geoErr) => {
        setLoading(false);
        if (geoErr.code === geoErr.PERMISSION_DENIED) {
          setError("Location permission denied. Allow location access or type a place name.");
        } else {
          setError("Could not read your location. Try entering a city or postal code.");
        }
      },
      { enableHighAccuracy: true, timeout: 12_000 }
    );
  };

  const handleCreate = async () => {
    setError(null);
    const loc = crudLocation.trim() || query.trim();
    if (!loc) {
      setError("Enter a location to save.");
      return;
    }
    setLoading(true);
    try {
      await createRecord({
        location_input: loc,
        date_start: dateStart,
        date_end: dateEnd,
        notes: notes || null,
      });
      setCrudLocation("");
      setNotes("");
      await loadRecords();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not create record.");
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm("Delete this saved range?")) return;
    setError(null);
    try {
      await deleteRecord(id);
      await loadRecords();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Delete failed.");
    }
  };

  const startEdit = (r: WeatherRecord) => {
    setEditingId(r.id);
    setCrudLocation(r.location_input);
    setDateStart(r.date_start);
    setDateEnd(r.date_end);
    setNotes(r.notes || "");
    window.scrollTo({ top: document.body.scrollHeight, behavior: "smooth" });
  };

  const handleUpdate = async () => {
    if (editingId == null) return;
    setError(null);
    setLoading(true);
    try {
      await updateRecord(editingId, {
        location_input: crudLocation.trim(),
        date_start: dateStart,
        date_end: dateEnd,
        notes: notes || null,
      });
      setEditingId(null);
      setCrudLocation("");
      setNotes("");
      await loadRecords();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Update failed.");
    } finally {
      setLoading(false);
    }
  };

  const cancelEdit = () => {
    setEditingId(null);
    setCrudLocation("");
    setNotes("");
  };

  const tips =
    data?.current != null
      ? travelTips(
          data.current.weather_code,
          data.current.wind_speed_kmh,
          data.forecast.days[0]?.precip_probability ?? null
        )
      : [];

  return (
    <div className="app">
      <header className="site-header">
        <p className="eyebrow">PM Accelerator · Full-stack assessment</p>
        <h1>Weather workspace — {DEVELOPER_NAME}</h1>
        <p className="sub">
          Live weather (Open-Meteo), 5-day forecast, geolocation, SQLite CRUD, exports, and map +
          Wikipedia / YouTube enrichment.
        </p>
      </header>

      <section className="panel">
        <h2>Look up weather</h2>
        <div className="row">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="City, landmark, postal code, or region"
            aria-label="Location search"
            style={{ flex: "1 1 220px" }}
          />
          <button type="button" disabled={loading} onClick={() => void runSearch(query)}>
            {loading ? "Loading…" : "Get weather"}
          </button>
          <button type="button" className="secondary" disabled={loading} onClick={useMyLocation}>
            Use my location
          </button>
        </div>
        <p className="hint">
          Coordinates work via browser geolocation; named places use Open-Meteo geocoding (fuzzy
          search).
        </p>
        {error && <div className="error">{error}</div>}
        {enrichmentNotice && !error && <div className="warn">{enrichmentNotice}</div>}
      </section>

      {data && (
        <>
          <section className="panel">
            <h2>Current conditions — {data.location_label}</h2>
            <div className="current-grid">
              <div className="stat">
                <span>{wmoIcon(data.current.weather_code)}</span>
                <strong>
                  {data.current.temperature_c != null
                    ? `${data.current.temperature_c.toFixed(1)} °C`
                    : "—"}
                </strong>
                <span>temperature</span>
              </div>
              <div className="stat">
                <strong>
                  {data.current.relative_humidity != null
                    ? `${data.current.relative_humidity}%`
                    : "—"}
                </strong>
                <span>humidity</span>
              </div>
              <div className="stat">
                <strong>
                  {data.current.wind_speed_kmh != null
                    ? `${data.current.wind_speed_kmh.toFixed(0)} km/h`
                    : "—"}
                </strong>
                <span>wind</span>
              </div>
            </div>

            <div className="tips">
              <h3>Travel &amp; planning cues</h3>
              <ul>
                {tips.map((t) => (
                  <li key={t}>{t}</li>
                ))}
              </ul>
            </div>
          </section>

          <section className="panel">
            <h2>5-day forecast</h2>
            <div className="forecast-grid">
              {data.forecast.days.map((d) => (
                <div className="day-card" key={d.date}>
                  <div className="emoji">{wmoIcon(d.weather_code)}</div>
                  <div>
                    <strong>{d.date}</strong>
                  </div>
                  <div>
                    {d.temp_min_c != null ? `${d.temp_min_c.toFixed(0)}` : "—"} /{" "}
                    {d.temp_max_c != null ? `${d.temp_max_c.toFixed(0)}` : "—"} °C
                  </div>
                  {d.precip_probability != null && (
                    <div className="hint">Rain chance: {d.precip_probability}%</div>
                  )}
                </div>
              ))}
            </div>
          </section>

          <section className="panel">
            <h2>Map &amp; related context</h2>
            <p className="hint">
              OpenStreetMap tiles. Optional: set <code>YOUTUBE_DATA_API_KEY</code> on the server for
              an embedded video. Wikipedia uses a compliant API User-Agent; set{" "}
              <code>WIKIPEDIA_CONTACT_URL</code> on the backend if you deploy publicly.
            </p>
            <MapPreview lat={data.latitude} lon={data.longitude} label={data.location_label} />
            {enrich && (
              <div>
                {!enrich.wikipedia_summary && (
                  <p className="hint muted">
                    No Wikipedia excerpt this time (API limits or blocking). Links and map still work.
                  </p>
                )}
                <div className="link-row">
                  <a className="link-pill" href={enrich.map_osm_url} target="_blank" rel="noreferrer">
                    OpenStreetMap
                  </a>
                  <a
                    className="link-pill"
                    href={enrich.youtube_search_url}
                    target="_blank"
                    rel="noreferrer"
                  >
                    YouTube search
                  </a>
                  {enrich.wikipedia_url && (
                    <a
                      className="link-pill"
                      href={enrich.wikipedia_url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Wikipedia article
                    </a>
                  )}
                </div>
                {enrich.wikipedia_summary && (
                  <p className="wiki-extract">{enrich.wikipedia_summary}</p>
                )}
                {enrich.youtube_embed_url && (
                  <div className="embed-wrap">
                    <iframe
                      title="YouTube preview"
                      width="100%"
                      height="240"
                      src={enrich.youtube_embed_url}
                      allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                      allowFullScreen
                    />
                  </div>
                )}
              </div>
            )}
          </section>
        </>
      )}

      <section className="panel">
        <h2>Saved ranges (CRUD + validation on server)</h2>
        <p className="hint">
          Create stores resolved coordinates and daily min/max temperatures for the date range
          (archive + forecast). Update re-validates location and refreshes temperatures. Export
          downloads all rows.
        </p>
        <div className="row" style={{ marginTop: "0.75rem" }}>
          <input
            type="text"
            value={crudLocation}
            onChange={(e) => setCrudLocation(e.target.value)}
            placeholder="Location for saved range"
            aria-label="CRUD location"
            style={{ flex: "1 1 200px" }}
          />
          <input type="date" value={dateStart} onChange={(e) => setDateStart(e.target.value)} />
          <input type="date" value={dateEnd} onChange={(e) => setDateEnd(e.target.value)} />
        </div>
        <textarea
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          placeholder="Optional notes"
          style={{ marginTop: "0.5rem" }}
        />
        <div className="row" style={{ marginTop: "0.5rem" }}>
          {editingId == null ? (
            <button type="button" disabled={loading} onClick={() => void handleCreate()}>
              Save range to database
            </button>
          ) : (
            <>
              <button type="button" disabled={loading} onClick={() => void handleUpdate()}>
                Update record #{editingId}
              </button>
              <button type="button" className="secondary" onClick={cancelEdit}>
                Cancel edit
              </button>
            </>
          )}
        </div>

        <div className="records-table-wrap">
          <table className="records">
            <thead>
              <tr>
                <th>ID</th>
                <th>Resolved place</th>
                <th>Range</th>
                <th>Days</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {records.map((r) => (
                <tr key={r.id}>
                  <td>{r.id}</td>
                  <td>
                    <div>{r.resolved_display_name}</div>
                    <div className="hint">in: {r.location_input}</div>
                  </td>
                  <td>
                    {r.date_start} → {r.date_end}
                  </td>
                  <td>{r.temperatures.length}</td>
                  <td className="actions-cell">
                    <button type="button" className="secondary" onClick={() => startEdit(r)}>
                      Edit
                    </button>{" "}
                    <button type="button" className="danger" onClick={() => void handleDelete(r.id)}>
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {records.length === 0 && <p className="hint">No saved records yet.</p>}
        </div>
      </section>

      <section className="panel">
        <h2>Export database</h2>
        <p className="hint">JSON, CSV, XML, Markdown, PDF — generated by the FastAPI backend.</p>
        <div className="export-row">
          <a href={exportUrl("json")}>JSON</a>
          <a href={exportUrl("csv")}>CSV</a>
          <a href={exportUrl("xml")}>XML</a>
          <a href={exportUrl("markdown")}>Markdown</a>
          <a href={exportUrl("pdf")}>PDF</a>
        </div>
      </section>

      <footer className="site-footer">
        <div className="site-footer-grid">
          <div className="site-footer-about">
            <div className="site-footer-mark" aria-hidden>
              <span>PM</span>
            </div>
            <div>
              <h3 className="site-footer-heading">PM Accelerator</h3>
              <p className="site-footer-copy">{PM_ACCELERATOR_DESCRIPTION}</p>
            </div>
          </div>

          <a
            className="linkedin-card"
            href={PM_ACCELERATOR_LINKEDIN}
            target="_blank"
            rel="noopener noreferrer"
          >
            <span className="linkedin-card__icon-wrap" aria-hidden>
              <LinkedInLogo className="linkedin-card__icon" />
            </span>
            <span className="linkedin-card__body">
              <span className="linkedin-card__title">Product Manager Accelerator</span>
              <span className="linkedin-card__hint">Open company page on LinkedIn →</span>
            </span>
          </a>
        </div>

        <div className="site-footer-badges" role="list">
          <div className="assessment-pill" role="listitem">
            <span className="assessment-pill__num">1</span>
            <span className="assessment-pill__text">
              <strong>Frontend</strong>
              <span className="assessment-pill__sub">
                React, responsive UI, APIs, 5-day forecast, errors
              </span>
            </span>
          </div>
          <div className="assessment-pill" role="listitem">
            <span className="assessment-pill__num">2</span>
            <span className="assessment-pill__text">
              <strong>Backend</strong>
              <span className="assessment-pill__sub">
                SQLite CRUD, REST, exports, Open-Meteo, Wikipedia, YouTube, OSM
              </span>
            </span>
          </div>
        </div>
      </footer>
    </div>
  );
}
