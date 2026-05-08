import csv
import io
import json
import xml.etree.ElementTree as ET
from datetime import datetime

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session

from .models import WeatherRecord


def records_to_dicts(db: Session) -> list[dict]:
    rows = db.query(WeatherRecord).order_by(WeatherRecord.id.asc()).all()
    out = []
    for r in rows:
        temps = json.loads(r.temperatures_json)
        out.append(
            {
                "id": r.id,
                "location_input": r.location_input,
                "resolved_display_name": r.resolved_display_name,
                "latitude": r.latitude,
                "longitude": r.longitude,
                "country_code": r.country_code,
                "date_start": r.date_start.isoformat(),
                "date_end": r.date_end.isoformat(),
                "temperatures": temps,
                "notes": r.notes,
                "created_at": r.created_at.isoformat() if r.created_at else None,
                "updated_at": r.updated_at.isoformat() if r.updated_at else None,
            }
        )
    return out


def export_json(db: Session) -> str:
    return json.dumps(records_to_dicts(db), indent=2)


def export_csv(db: Session) -> str:
    buf = io.StringIO()
    data = records_to_dicts(db)
    if not data:
        return "id,location_input,resolved_display_name,date_start,date_end,notes\n"
    writer = csv.writer(buf)
    writer.writerow(
        [
            "id",
            "location_input",
            "resolved_display_name",
            "latitude",
            "longitude",
            "country_code",
            "date_start",
            "date_end",
            "temperatures_json",
            "notes",
            "created_at",
            "updated_at",
        ]
    )
    for r in data:
        writer.writerow(
            [
                r["id"],
                r["location_input"],
                r["resolved_display_name"],
                r["latitude"],
                r["longitude"],
                r["country_code"] or "",
                r["date_start"],
                r["date_end"],
                json.dumps(r["temperatures"]),
                (r["notes"] or "").replace("\n", " "),
                r["created_at"] or "",
                r["updated_at"] or "",
            ]
        )
    return buf.getvalue()


def export_xml(db: Session) -> str:
    root = ET.Element("weather_records")
    for r in records_to_dicts(db):
        el = ET.SubElement(root, "record")
        for key, val in r.items():
            child = ET.SubElement(el, key)
            if key == "temperatures" and isinstance(val, list):
                for row in val:
                    t = ET.SubElement(child, "day")
                    for dk, dv in row.items():
                        dcel = ET.SubElement(t, dk)
                        dcel.text = "" if dv is None else str(dv)
            else:
                child.text = "" if val is None else str(val)
    return ET.tostring(root, encoding="unicode")


def export_markdown(db: Session) -> str:
    lines = ["# Weather records export", "", f"Generated: {datetime.utcnow().isoformat()}Z", ""]
    for r in records_to_dicts(db):
        lines.append(f"## Record {r['id']}: {r['resolved_display_name']}")
        lines.append(f"- **Input:** {r['location_input']}")
        lines.append(f"- **Range:** {r['date_start']} → {r['date_end']}")
        lines.append(f"- **Coords:** {r['latitude']}, {r['longitude']}")
        if r.get("notes"):
            lines.append(f"- **Notes:** {r['notes']}")
        lines.append("")
        lines.append("| Date | Min °C | Max °C |")
        lines.append("|------|--------|--------|")
        for row in r["temperatures"]:
            lines.append(
                f"| {row.get('date')} | {row.get('temp_min_c')} | {row.get('temp_max_c')} |"
            )
        lines.append("")
    return "\n".join(lines)


def export_pdf(db: Session) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    width, height = letter
    y = height - 50
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, "Weather records export")
    y -= 28
    c.setFont("Helvetica", 9)
    c.drawString(50, y, f"Generated: {datetime.utcnow().isoformat()}Z")
    y -= 20
    for r in records_to_dicts(db):
        if y < 80:
            c.showPage()
            y = height - 50
            c.setFont("Helvetica", 9)
        block = (
            f"#{r['id']} {r['resolved_display_name']} | {r['date_start']}–{r['date_end']}\n"
            f"Input: {r['location_input']}\n"
            f"Coords: {r['latitude']}, {r['longitude']}\n"
        )
        if r.get("notes"):
            block += f"Notes: {r['notes']}\n"
        for row in r["temperatures"][:14]:
            block += f"  {row.get('date')}: min {row.get('temp_min_c')} max {row.get('temp_max_c')}\n"
        if len(r["temperatures"]) > 14:
            block += f"  ... ({len(r['temperatures'])} days total)\n"
        for line in block.split("\n"):
            c.drawString(50, y, line[:120])
            y -= 12
            if y < 50:
                c.showPage()
                y = height - 50
        y -= 8
    c.save()
    return buf.getvalue()
