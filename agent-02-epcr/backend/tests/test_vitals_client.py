import httpx

from app import vitals_client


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


async def test_fetch_vitals_snapshot_success(monkeypatch):
    class SuccessClient(_FakeAsyncClient):
        async def get(self, url, **kwargs):
            return _FakeResponse(200, {"latest_vitals": {"heart_rate_bpm": 111}})

    monkeypatch.setattr(vitals_client.httpx, "AsyncClient", SuccessClient)
    result = await vitals_client.fetch_vitals_snapshot("run_abc")
    assert result == {"heart_rate_bpm": 111}


async def test_fetch_vitals_snapshot_404_returns_none(monkeypatch):
    class NotFoundClient(_FakeAsyncClient):
        async def get(self, url, **kwargs):
            return _FakeResponse(404)

    monkeypatch.setattr(vitals_client.httpx, "AsyncClient", NotFoundClient)
    result = await vitals_client.fetch_vitals_snapshot("run_missing")
    assert result is None


async def test_fetch_vitals_snapshot_timeout_returns_none(monkeypatch):
    class TimeoutClient(_FakeAsyncClient):
        async def get(self, url, **kwargs):
            raise httpx.TimeoutException("timed out")

    monkeypatch.setattr(vitals_client.httpx, "AsyncClient", TimeoutClient)
    result = await vitals_client.fetch_vitals_snapshot("run_slow")
    assert result is None


async def test_fetch_vitals_snapshot_connection_error_returns_none(monkeypatch):
    class RefusedClient(_FakeAsyncClient):
        async def get(self, url, **kwargs):
            raise httpx.ConnectError("refused")

    monkeypatch.setattr(vitals_client.httpx, "AsyncClient", RefusedClient)
    result = await vitals_client.fetch_vitals_snapshot("run_down")
    assert result is None
