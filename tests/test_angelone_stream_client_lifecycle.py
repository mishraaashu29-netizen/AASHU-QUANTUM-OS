import json
import struct
import threading
import time

from aashu_quantum.data.angelone_stream_client import AngelOneLTPStream


def ltp_packet(token="26000", ltp_raw=2512345):
    token_bytes = token.encode("ascii").ljust(25, b"\\x00")
    return (
        bytes([1, 1]) + token_bytes
        + struct.pack("<q", 7)
        + struct.pack("<q", 1_800_000_000_000)
        + struct.pack("<q", ltp_raw)
    )


class FakeSocket:
    def __init__(self, packet):
        self.packet = packet
        self.closed = threading.Event()
        self.sent = []
        self.delivered = False

    def settimeout(self, _seconds):
        pass

    def send(self, value):
        self.sent.append(value)

    def recv(self):
        if not self.delivered:
            self.delivered = True
            return self.packet
        self.closed.wait(0.05)
        if self.closed.is_set():
            raise OSError("socket closed")
        raise TimeoutError("timed out")

    def close(self):
        self.closed.set()


def test_stream_connects_subscribes_decodes_tick_and_stops_cleanly():
    packet = ltp_packet()
    socket = FakeSocket(packet)
    credentials = {
        "jwt": "jwt-test", "api_key": "api-test",
        "client_code": "client-test", "feed_token": "feed-test",
    }
    stream = AngelOneLTPStream(
        lambda: credentials,
        socket_factory=lambda *_args, **_kwargs: socket,
    )

    started = stream.start({"NSE": ["26000"]})
    assert started["state"] == "CONNECTING"

    deadline = time.monotonic() + 3
    latest = {"ticks": [], "live_verified": False}
    while time.monotonic() < deadline:
        latest = stream.latest()
        if latest["live_verified"]:
            break
        time.sleep(0.01)

    assert latest["live_verified"] is True
    assert latest["stale"] is False
    assert latest["ticks"][0]["exchange"] == "NSE"
    assert latest["ticks"][0]["token"] == "26000"
    assert latest["ticks"][0]["ltp"] == 25123.45

    assert socket.sent
    subscription = json.loads(socket.sent[0])
    assert subscription == {
        "action": 1,
        "params": {
            "mode": 1,
            "tokenList": [{"exchangeType": 1, "tokens": ["26000"]}],
        },
    }

    stopped = stream.stop()
    assert stopped["state"] == "STOPPED"
    assert stopped["live_orders_enabled"] is False
    assert socket.closed.is_set()
