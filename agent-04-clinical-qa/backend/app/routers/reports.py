from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app import cqi_report
from app.db import get_session
from app.pdf_export import render_pdf

router = APIRouter()


@router.get("/v1/reports/cqi")
async def get_cqi_report(
    period: str = "latest", format: str = "json", session: AsyncSession = Depends(get_session)
):
    if not await cqi_report.is_known_period(session, period):
        raise HTTPException(status_code=404, detail="Unknown report period")

    report = await cqi_report.build_report(session, period=period)

    if format == "pdf":
        html = cqi_report.render_cqi_html(report)
        pdf_bytes = render_pdf(html)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={report['report_id']}.pdf"},
        )

    return report
