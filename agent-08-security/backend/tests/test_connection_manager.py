from app.connection_manager import ConnectionManager


class _Socket:
    def __init__(self, on_send=None):
        self.received = []
        self._on_send = on_send

    async def accept(self):
        pass

    async def send_text(self, payload):
        if self._on_send:
            await self._on_send()
        self.received.append(payload)


async def test_client_connecting_during_broadcast_does_not_break_it():
    manager = ConnectionManager()

    async def join():
        await manager.connect(_Socket())

    first = _Socket(on_send=join)
    await manager.connect(first)
    await manager.broadcast({"type": "flow"})
    assert len(first.received) == 1
