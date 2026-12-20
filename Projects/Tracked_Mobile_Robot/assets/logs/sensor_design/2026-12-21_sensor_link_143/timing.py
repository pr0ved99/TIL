"""Read the video track's decoding and presentation intervals in these two MOVs."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.with_name('2026-12-21_sensor_link_142')


def boxes(data, name):
    start = 0
    while start < len(data):
        length, key = struct.unpack_from('>I4s', data, start)
        if length < 8 or start + length > len(data):
            raise ValueError('unsupported atom size')
        if key == name:
            yield data[start+8:start+length]
        start += length


def child(data, name):
    result, = boxes(data, name)
    return result


def expand(table, signed=False):
    n, = struct.unpack_from('>I', table, 4)
    if len(table) != 8 + n*8:
        raise ValueError('invalid time table')
    pairs = struct.iter_unpack('>Ii' if signed else '>II', table[8:])
    return [step for count, step in pairs for _ in range(count)]


def inspect(folder, name):
    movie = (folder/'raw'/name).read_bytes()
    sha = hashlib.sha256(movie).hexdigest()
    if f'{sha}  raw/{name}' not in (folder/'raw.sha256').read_text().splitlines():
        raise ValueError('wrong source')
    streams = [child(t, b'mdia') for t in boxes(child(movie, b'moov'), b'trak')]
    video, = [m for m in streams if child(m, b'hdlr')[8:12] == b'vide']
    header = child(video, b'mdhd')
    hz, = struct.unpack_from('>I', header, 20 if header[0] else 12)
    table = child(child(video, b'minf'), b'stbl')
    count, = struct.unpack_from('>I', child(table, b'stsz'), 8)
    durations = expand(child(table, b'stts'))
    offsets = next(boxes(table, b'ctts'), None)
    # These two QuickTime files store negative reorder offsets even in version 0.
    delays = expand(offsets, signed=True) if offsets is not None else [0]*count
    if len(durations) != count or len(delays) != count:
        raise ValueError('sample count mismatch')
    tick = 0
    pts = []
    for duration, delay in zip(durations, delays):
        pts.append(tick+delay)
        tick += duration
    pts.sort()
    gaps = Counter(b-a for a, b in zip(pts, pts[1:]))
    return dict(source=name, sha256=sha, timescale_hz=hz, frames=count,
                decode_duration_ticks=dict(Counter(durations)), presentation_gap_ticks=dict(gaps),
                duration_s=tick/hz, average_fps=count*hz/tick)


if __name__ == '__main__':
    result = [inspect(PREVIOUS, 'IMG_3801.MOV'), inspect(HERE, 'IMG_3802.MOV')]
    (HERE/'timing.json').write_text(json.dumps(result, indent=2)+'\n')
