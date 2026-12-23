import httpx

from app import pcr_source


class _FakeResponse:
    def __init__(self, status_code, json_data=None):
        self.status_code = status_code
        self._json = json_data or {}

    def json(self):
        return self._json


class _FakeAsyncClient:
    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False


_LIVE_CLEARED_BODY = {
    "call_id": "call_abc123",
    "status": "cleared",
    "nemsis_elements": {"eDisposition.18": "Emergent (Lights and Siren)", "eProcedures.03": "12-Lead ECG Acquisition"},
    "completeness": {"required_total": 10, "populated": 9, "missing": ["eVitals.06"]},
}


async def test_get_pcr_live_success_returns_agent02_source(monkeypatch):
    class SuccessClient(_FakeAsyncClient):
        async def get(self, url, **kwargs):
            return _FakeResponse(200, _LIVE_CLEARED_BODY)

    monkeypatch.setattr(pcr_source.httpx, "AsyncClient", SuccessClient)
    result = await pcr_source.get_pcr("call_abc123")
    assert result.source == "agent02_live"
    assert result.call_id == "call_abc123"
    assert result.nemsis_elements["eDisposition.18"] == "Emergent (Lights and Siren)"
    assert result.completeness.missing == ["eVitals.06"]


async def test_get_pcr_falls_back_when_call_not_cleared(monkeypatch):
    class OpenCallClient(_FakeAsyncClient):
        async def get(self, url, **kwargs):
            return _FakeResponse(200, {**_LIVE_CLEARED_BODY, "status": "open"})

    monkeypatch.setattr(pcr_source.httpx, "AsyncClient", OpenCallClient)
    result = await pcr_source.get_pcr("call_still_open")
    assert result.source == "synthetic"
    assert result.call_id.startswith("bill_synth_")
    assert result.requested_call_id == "call_still_open"


async def test_get_pcr_falls_back_on_404(monkeypatch):
    class NotFoundClient(_FakeAsyncClient):
        async def get(self, url, **kwargs):
            return _FakeResponse(404)

    monkeypatch.setattr(pcr_source.httpx, "AsyncClient", NotFoundClient)
    result = await pcr_source.get_pcr("call_does_not_exist")
    assert result.source == "synthetic"


async def test_get_pcr_falls_back_on_timeout(monkeypatch):
    class TimeoutClient(_FakeAsyncClient):
        async def get(self, url, **kwargs):
            raise httpx.TimeoutException("timed out")

    monkeypatch.setattr(pcr_source.httpx, "AsyncClient", TimeoutClient)
    result = await pcr_source.get_pcr("call_slow")
    assert result.source == "synthetic"


async def test_get_pcr_falls_back_on_connect_error(monkeypatch):
    class RefusedClient(_FakeAsyncClient):
        async def get(self, url, **kwargs):
            raise httpx.ConnectError("refused")

    monkeypatch.setattr(pcr_source.httpx, "AsyncClient", RefusedClient)
    result = await pcr_source.get_pcr("call_down")
    assert result.source == "synthetic"


async def test_get_pcr_blank_call_id_never_hits_network(monkeypatch):
    def _explode(*args, **kwargs):
        raise AssertionError("must not construct AsyncClient for blank/new call_id")

    monkeypatch.setattr(pcr_source.httpx, "AsyncClient", _explode)
    result = await pcr_source.get_pcr(None)
    assert result.source == "synthetic"
    assert result.requested_call_id is None


async def test_get_pcr_new_sentinel_never_hits_network(monkeypatch):
    def _explode(*args, **kwargs):
        raise AssertionError("must not construct AsyncClient for 'new' sentinel")

    monkeypatch.setattr(pcr_source.httpx, "AsyncClient", _explode)
    result = await pcr_source.get_pcr("new")
    assert result.source == "synthetic"


async def test_new_sentinel_generates_fresh_random_pcr_each_time(monkeypatch):
    def _explode(*args, **kwargs):
        raise AssertionError("must not construct AsyncClient for 'new' sentinel")

    monkeypatch.setattr(pcr_source.httpx, "AsyncClient", _explode)
    call_ids = {(await pcr_source.get_pcr("new")).call_id for _ in range(10)}
    assert len(call_ids) > 1


async def test_unreachable_specific_call_id_gives_deterministic_fallback(monkeypatch):
    class RefusedClient(_FakeAsyncClient):
        async def get(self, url, **kwargs):
            raise httpx.ConnectError("refused")

    monkeypatch.setattr(pcr_source.httpx, "AsyncClient", RefusedClient)
    result_a = await pcr_source.get_pcr("call_typo123")
    result_b = await pcr_source.get_pcr("call_typo123")
    assert result_a.call_id == result_b.call_id
