import math

EARTH_R = 6_371_000.0
# acima disto entre dois pontos e salto de GPS, nao corrida (m/s)
MAX_SPEED = 12.0
# pontos com precisao pior que isto sao ignorados (m)
MAX_ACCURACY = 50.0


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_R * math.asin(math.sqrt(a))


def accumulate(points: list[list[float]], new: list[list[float]], distance: float) -> tuple[list[list[float]], float]:
    """Acrescenta pontos novos e devolve a lista e a distancia total atualizadas."""
    out = list(points)
    for lat, lon, t in new:
        if out:
            plat, plon, pt = out[-1]
            dt = (t - pt) / 1000
            if dt <= 0:
                continue
            step = haversine(plat, plon, lat, lon)
            if step / dt > MAX_SPEED:
                continue
            distance += step
        out.append([lat, lon, t])
    return out, distance


def total_distance(points: list[list[float]]) -> float:
    _, dist = accumulate([], points, 0.0)
    return dist
