"""Minimal offline reader for the original, uncompressed MCAP chunks in this test."""
from pathlib import Path
from struct import unpack_from
import zlib


def records(buf):
    offset = 0
    while offset < len(buf):
        op,size = unpack_from("<BQ", buf, offset)
        offset += 9
        end = offset + size
        if end > len(buf):
            raise ValueError("Truncated MCAP record")
        body = buf[offset:end]
        if op == 6:
            # Chunk stores time bounds, uncompressed size, CRC, compression and data.
            length, crc, name_length = unpack_from("<QII", body, 16)
            if name_length or length != len(body)-40 or unpack_from("<Q",body,32)[0] != length:
                raise ValueError("This audit expects the uncompressed recording")
            if crc and zlib.crc32(body[40:]) != crc:
                raise ValueError("Chunk CRC mismatch")
            yield from records(body[40:])
        else:
            yield op, body
        offset = end


def messages(path):
    channels = {}
    buf = memoryview(path.read_bytes())
    magic = b"\x89MCAP0\r\n"
    if buf[:8] != magic or buf[-8:] != magic:
        raise ValueError("Not a complete MCAP")
    for op, body in records(buf[8:-8]):
        if op == 4:
            channel, _, size = unpack_from("<HHI",body)
            channels[channel] = bytes(body[8:8+size]).decode()
        if op == 5:
            channel, seq, logged, sent = unpack_from("<HIQQ",body)
            yield channels[channel], logged, sent, body[22:]
