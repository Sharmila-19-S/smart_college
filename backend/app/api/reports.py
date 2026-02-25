from io import BytesIO, StringIO
from datetime import date

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.analytics_record import AnalyticsRecord

router = APIRouter(prefix="/reports", tags=["reports"])


def _parse_daily_label(label: str) -> date | None:
    try:
        return date.fromisoformat(label)
    except Exception:
        return None


def _daily_rows_filtered(rows: list[AnalyticsRecord], start_date: date | None, end_date: date | None) -> list[tuple[date, AnalyticsRecord]]:
    filtered: list[tuple[date, AnalyticsRecord]] = []
    for row in rows:
        if row.bucket != "daily":
            continue
        day = _parse_daily_label(row.label)
        if day is None:
            continue
        if start_date is not None and day < start_date:
            continue
        if end_date is not None and day > end_date:
            continue
        filtered.append((day, row))
    filtered.sort(key=lambda x: x[0])
    return filtered


@router.get("/csv")
def download_csv(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(AnalyticsRecord).order_by(AnalyticsRecord.id)).all()
    filtered = _daily_rows_filtered(rows, start_date, end_date)
    buffer = StringIO()
    buffer.write("date,energy_kwh,cost_saved_inr,zone_1,zone_2,zone_3,zone_4\n")
    for day, r in filtered:
        # Prefix apostrophe so spreadsheet apps keep this as text and avoid showing ###.
        date_text = "'" + day.strftime("%d-%b-%Y")
        buffer.write(f"{date_text},{r.energy_kwh},{r.cost_saved_inr},{r.zone_1},{r.zone_2},{r.zone_3},{r.zone_4}\n")
    byte_data = BytesIO(buffer.getvalue().encode("utf-8"))
    return StreamingResponse(byte_data, media_type="text/csv", headers={"Content-Disposition": "attachment; filename=smart_college_report.csv"})


@router.get("/pdf")
def download_pdf(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(AnalyticsRecord)).all()
    filtered = _daily_rows_filtered(rows, start_date, end_date)
    total_energy = round(sum(r.energy_kwh for _, r in filtered), 2)
    total_cost = round(sum(r.cost_saved_inr for _, r in filtered), 2)
    period = f"{start_date.isoformat() if start_date else 'begin'} to {end_date.isoformat() if end_date else 'today'}"

    # Minimal PDF payload for prototype reporting.
    text = (
        "Smart College Automation Report\\n"
        f"Period: {period}\\n"
        f"Total Energy Saved (kWh): {total_energy}\\n"
        f"Total Cost Saved (INR): {total_cost}"
    )
    stream = f"BT /F1 14 Tf 50 760 Td ({text}) Tj ET"
    pdf = f"%PDF-1.4\n1 0 obj<< /Type /Catalog /Pages 2 0 R>>endobj\n2 0 obj<< /Type /Pages /Kids [3 0 R] /Count 1>>endobj\n3 0 obj<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R>>endobj\n4 0 obj<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica>>endobj\n5 0 obj<< /Length {len(stream)} >>stream\n{stream}\nendstream endobj\nxref\n0 6\n0000000000 65535 f \n0000000010 00000 n \n0000000060 00000 n \n0000000117 00000 n \n0000000243 00000 n \n0000000313 00000 n \ntrailer<< /Root 1 0 R /Size 6>>\nstartxref\n390\n%%EOF"
    return StreamingResponse(BytesIO(pdf.encode("latin-1", errors="ignore")), media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=smart_college_summary.pdf"})
