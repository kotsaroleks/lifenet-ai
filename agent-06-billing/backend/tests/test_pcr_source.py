import httpx
import pytest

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


async def test_get_pcr_raises_for_call_not_cleared(monkeypatch):
    class Client(_FakeAsyncClient):
        async def get(self, url, **kwargs):
            return _FakeResponse(200, {**_LIVE_CLEARED_BODY, "status": "open"})

    monkeypatch.setattr(pcr_source.httpx, "AsyncClient", Client)
    with pytest.raises(pcr_source.CallNotClearedError):
        await pcr_source.get_pcr("call_x")


async def test_get_pcr_raises_for_unknown_call(monkeypatch):
    class Client(_FakeAsyncClient):
        async def get(self, url, **kwargs):
            return _FakeResponse(404)

    monkeypatch.setattr(pcr_source.httpx, "AsyncClient", Client)
    with pytest.raises(pcr_source.CallNotFoundError):
        await pcr_source.get_pcr("call_x")


@pytest.mark.parametrize("error", [httpx.TimeoutException("timed out"), httpx.ConnectError("refused")])
async def test_get_pcr_raises_when_agent02_is_unreachable(monkeypatch, error):
    class Client(_FakeAsyncClient):
        async def get(self, url, **kwargs):
            raise error

    monkeypatch.setattr(pcr_source.httpx, "AsyncClient", Client)
    with pytest.raises(pcr_source.PcrSourceUnavailableError):
        await pcr_source.get_pcr("call_x")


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
