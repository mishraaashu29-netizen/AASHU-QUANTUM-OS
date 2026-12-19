"""Strict parser for Angel One SmartAPI Streaming 2.0 LTP binary packets.

Only mode-1 (LTP) packets are decoded here. Quote/Snap Quote layouts are
intentionally rejected until their complete packet contracts are implemented.
All numeric fields are little-endian and prices are paise-scaled.
"""
from __future__ import annotations

import struct
from typing import Any

LTP_PACKET_SIZE = 51
EXCHANGE_TYPES = {
    1: "NSE", 2: "NFO", 3: "BSE", 4: "BFO", 5: "MCX",
}


class AngelOneStreamPacketError(ValueError):
    """Raised when a streaming packet is malformed or unsupported."""


def parse_ltp_packet(packet: bytes | bytearray | memoryview) -> dict[str, Any]:
    """Decode one documented 51-byte mode-1 packet into a normalized tick."""
    raw = bytes(packet)
    if len(raw) != LTP_PACKET_SIZE:
        raise AngelOneStreamPacketError(
            f"LTP packet must be exactly {LTP_PACKET_SIZE} bytes"
        )

    mode = raw[0]
    if mode != 1:
        raise AngelOneStreamPacketError("Only LTP mode (1) is currently supported")

    exchange_code = raw[1]
    exchange = EXCHANGE_TYPES.get(exchange_code)
    if exchange is None:
        raise AngelOneStreamPacketError("Unsupported exchange type")

    token_bytes = raw[2:27].split(b"\\x00", 1)[0]
    try:
        token = token_bytes.decode("ascii")
    except UnicodeDecodeError as exc:
        raise AngelOneStreamPacketError("Instrument token is not ASCII") from exc
    if not token or not token.isdigit():
        raise AngelOneStreamPacketError("Instrument token must be numeric")

    sequence = struct.unpack_from("<q", raw, 27)[0]
    exchange_timestamp_ms = struct.unpack_from("<q", raw, 35)[0]
    ltp_raw = struct.unpack_from("<q", raw, 43)[0]
    if sequence < 0 or exchange_timestamp_ms < 0 or ltp_raw < 0:
        raise AngelOneStreamPacketError("Packet contains a negative numeric field")

    return {
        "mode": "LTP",
        "exchange": exchange,
        "exchange_type": exchange_code,
        "token": token,
        "sequence": sequence,
        "exchange_timestamp_ms": exchange_timestamp_ms,
        "ltp": ltp_raw / 100.0,
        "price_scale": 100,
    }
