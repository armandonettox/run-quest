import io
from datetime import datetime, timezone

import fitdecode
import gpxpy

SEMICIRCLE = 180 / 2**31


def parse_gpx(data: bytes) -> list[list[float]]:
    gpx = gpxpy.parse(data.decode("utf-8", errors="replace"))
    out: list[list[float]] = []
    for track in gpx.tracks:
        for seg in track.segments:
            for p in seg.points:
                if p.time is None:
                    continue
                out.append([p.latitude, p.longitude, int(p.time.timestamp() * 1000)])
    return out


def parse_fit(data: bytes) -> list[list[float]]:
    out: list[list[float]] = []
    with fitdecode.FitReader(io.BytesIO(data)) as reader:
        for frame in reader:
            if not isinstance(frame, fitdecode.FitDataMessage) or frame.name != "record":
                continue
            if not (frame.has_field("position_lat") and frame.has_field("position_long") and frame.has_field("timestamp")):
                continue
            lat = frame.get_value("position_lat")
            lon = frame.get_value("position_long")
            ts = frame.get_value("timestamp")
            if lat is None or lon is None or ts is None:
                continue
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=timezone.utc)
            out.append([lat * SEMICIRCLE, lon * SEMICIRCLE, int(ts.timestamp() * 1000)])
    return out


def to_gpx(name: str, points: list[list[float]]) -> bytes:
    gpx = gpxpy.gpx.GPX()
    track = gpxpy.gpx.GPXTrack(name=name)
    seg = gpxpy.gpx.GPXTrackSegment()
    for lat, lon, t in points:
        seg.points.append(gpxpy.gpx.GPXTrackPoint(lat, lon, time=datetime.fromtimestamp(t / 1000, tz=timezone.utc)))
    track.segments.append(seg)
    gpx.tracks.append(track)
    return gpx.to_xml().encode()
