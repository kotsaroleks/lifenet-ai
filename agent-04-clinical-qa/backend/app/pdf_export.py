"""WeasyPrint HTML -> PDF wrapper -- pure Python, no headless-Chrome binary
needed in the container, simpler than a browser-driven pipeline for a PoC's
single report type.
"""

from __future__ import annotations

from weasyprint import HTML
from weasyprint.urls import URLFetcher

# The report is fully self-contained. Without this, WeasyPrint would follow any
# file:// or http:// reference that ends up in the HTML. No protocol is allowed.
_NO_FETCHING = URLFetcher(allowed_protocols=())


def render_pdf(html: str) -> bytes:
    return HTML(string=html, url_fetcher=_NO_FETCHING).write_pdf()
