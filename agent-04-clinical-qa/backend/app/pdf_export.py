"""WeasyPrint HTML -> PDF wrapper -- pure Python, no headless-Chrome binary
needed in the container, simpler than a browser-driven pipeline for a PoC's
single report type.
"""

from __future__ import annotations

from weasyprint import HTML


def render_pdf(html: str) -> bytes:
    return HTML(string=html).write_pdf()
