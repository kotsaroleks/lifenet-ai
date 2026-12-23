import httpx

from app import osrm_client
from app.geo import LatLon

ORIGIN = LatLon(39.70, -104.90)
DEST = LatLon(39.75, -104.95)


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


async def test_get_drive_time_success_returns_osrm_source_and_geometry(monkeypatch):
    class SuccessClient(_FakeAsyncClient):
        async def get(self, url, **kwargs):
            return _FakeResponse(
                200,
                {
                    "code": "Ok",
                    "routes": [
                        {
                            "duration": 720.0,
                            "geometry": {"coordinates": [[-104.90, 39.70], [-104.95, 39.75]]},
                        }
                    ],
                },
            )

    monkeypatch.setattr(osrm_client.httpx, "AsyncClient", SuccessClient)
    result = await osrm_client.get_drive_time(ORIGIN, DEST)
    assert result.source == "osrm"
    assert result.drive_time_min == 12.0
    assert result.geometry == [(39.70, -104.90), (39.75, -104.95)]


async def test_get_drive_time_non_200_falls_back(monkeypatch):
    class ErrorClient(_FakeAsyncClient):
        async def get(self, url, **kwargs):
            return _FakeResponse(503)

    monkeypatch.setattr(osrm_client.httpx, "AsyncClient", ErrorClient)
    result = await osrm_client.get_drive_time(ORIGIN, DEST)
    assert result.source == "haversine_fallback"
    assert result.geometry is None
    assert result.drive_time_min > 0


async def test_get_drive_time_non_ok_code_falls_back(monkeypatch):
    class NoRouteClient(_FakeAsyncClient):
        async def get(self, url, **kwargs):
            return _FakeResponse(200, {"code": "NoRoute", "routes": []})

    monkeypatch.setattr(osrm_client.httpx, "AsyncClient", NoRouteClient)
    result = await osrm_client.get_drive_time(ORIGIN, DEST)
    assert result.source == "haversine_fallback"


async def test_get_drive_time_malformed_body_falls_back(monkeypatch):
    class MalformedClient(_FakeAsyncClient):
        async def get(self, url, **kwargs):
            return _FakeResponse(200, {"code": "Ok", "routes": [{"geometry": {}}]})

    monkeypatch.setattr(osrm_client.httpx, "AsyncClient", MalformedClient)
    result = await osrm_client.get_drive_time(ORIGIN, DEST)
    assert result.source == "haversine_fallback"


async def test_get_drive_time_timeout_falls_back(monkeypatch):
    class TimeoutClient(_FakeAsyncClient):
        async def get(self, url, **kwargs):
            raise httpx.TimeoutException("timed out")

    monkeypatch.setattr(osrm_client.httpx, "AsyncClient", TimeoutClient)
    result = await osrm_client.get_drive_time(ORIGIN, DEST)
    assert result.source == "haversine_fallback"


async def test_get_drive_time_connect_error_falls_back(monkeypatch):
    class RefusedClient(_FakeAsyncClient):
        async def get(self, url, **kwargs):
            raise httpx.ConnectError("refused")

    monkeypatch.setattr(osrm_client.httpx, "AsyncClient", RefusedClient)
    result = await osrm_client.get_drive_time(ORIGIN, DEST)
    assert result.source == "haversine_fallback"


async def test_fallback_drive_time_scales_with_distance():
    far = LatLon(40.7128, -74.0060)  # New York -- much farther than DEST
    near_result = osrm_client._haversine_fallback(ORIGIN, DEST)
    far_result = osrm_client._haversine_fallback(ORIGIN, far)
    assert far_result.drive_time_min > near_result.drive_time_min
