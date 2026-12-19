import struct

import pytest

from aashu_quantum.data.angelone_stream import (
    AngelOneStreamPacketError,
    parse_ltp_packet,
)


def make_packet(*, mode=1, exchange=1, token=b"26000", sequence=7, timestamp=1_700_000_000_000, ltp=2_500_125):
    raw = bytearray(51)
    raw[0] = mode
    raw[1] = exchange
    raw[2:27] = token.ljust(25, b"\\x00")
    struct.pack_into("<q", raw, 27, sequence)
    struct.pack_into("<q", raw, 35, timestamp)
    struct.pack_into("<q", raw, 43, ltp)
    return bytes(raw)


def test_parse_ltp_packet_normalizes_price_and_fields():
    tick = parse_ltp_packet(make_packet())
    assert tick == {
        "mode": "LTP", "exchange": "NSE", "exchange_type": 1,
        "token": "26000", "sequence": 7,
        "exchange_timestamp_ms": 1_700_000_000_000,
        "ltp": 25001.25, "price_scale": 100,
    }


def test_rejects_wrong_packet_length():
    with pytest.raises(AngelOneStreamPacketError, match="exactly 51"):
        parse_ltp_packet(b"short")


def test_rejects_quote_mode_until_implemented():
    with pytest.raises(AngelOneStreamPacketError, match="Only LTP"):
        parse_ltp_packet(make_packet(mode=2))


def test_rejects_unknown_exchange():
    with pytest.raises(AngelOneStreamPacketError, match="exchange"):
        parse_ltp_packet(make_packet(exchange=99))


def test_rejects_non_numeric_token():
    with pytest.raises(AngelOneStreamPacketError, match="numeric"):
        parse_ltp_packet(make_packet(token=b"SBIN-EQ"))


def test_rejects_negative_fields():
    with pytest.raises(AngelOneStreamPacketError, match="negative"):
        parse_ltp_packet(make_packet(ltp=-1))
