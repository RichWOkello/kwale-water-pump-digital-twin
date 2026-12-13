"""Terrain sampling and illustrative water trajectories for the Fusion site."""
import json
import math
import struct


def read_site(source, site_id="B/63/14"):
    script = source.read_text(encoding="utf-8-sig").strip()
    terrain = json.loads(script.split("=", 1)[1].rstrip(";"))
    site = next(site for site in terrain["sites"] if site["id"] == site_id)
    return {**site, "size": terrain["size"], "step": terrain["step"],
            "source": terrain["source"], "sourceSha256": terrain["sourceSha256"]}


def sample(site, east, north):
    """Relative elevation in metres. Fusion +X is east and +Y is north."""
    n, step = site["size"], site["step"]
    mid = (n - 1) / 2
    col = max(0, min(n - 1, east / step + mid))
    row = max(0, min(n - 1, mid - north / step))
    a, b = min(n - 2, int(row)), min(n - 2, int(col))
    u, v = col - b, row - a
    grid = site["height"]
    top = (1-u) * grid[a*n+b] + u * grid[a*n+b+1]
    bottom = (1-u) * grid[(a+1)*n+b] + u * grid[(a+1)*n+b+1]
    return ((1-v)*top + v*bottom - site["center"]) / 10


def heightfield(west, east, south, north, resolution, top, floor=None):
    """Triangle points in millimetres for Fusion mesh import."""
    count = resolution + 1
    grid = []
    for j in range(count):
        y = south + (north - south) * j / resolution
        for i in range(count):
            x = west + (east - west) * i / resolution
            grid.append((x, y, top(x, y)))
    triangles = []
    for j in range(resolution):
        for i in range(resolution):
            a = j * count + i
            b, d, c = a + 1, a + count, a + count + 1
            triangles.extend(((grid[a], grid[b], grid[c]), (grid[a], grid[c], grid[d])))
    if floor is None:
        return triangles
    boundary = (grid[:count-1] + [grid[j*count+resolution] for j in range(resolution)]
                + [grid[-1-i] for i in range(resolution)]
                + [grid[j*count] for j in range(resolution, 0, -1)])
    for a, b in zip(boundary, (*boundary[1:], boundary[0])):
        low_a, low_b = (a[0], a[1], floor(a[0], a[1])), (b[0], b[1], floor(b[0], b[1]))
        triangles.extend(((a, low_b, b), (a, low_a, low_b)))
    for a, b, c in triangles[:2 * resolution**2]:
        triangles.append(tuple((x, y, floor(x, y)) for x, y, _ in (a, c, b)))
    return triangles


def write_stl(path, triangles):
    with path.open("wb") as stream:
        stream.write(b"Kwale terrain mesh in millimetres".ljust(80, b" "))
        stream.write(struct.pack("<I", len(triangles)))
        for triangle in triangles:
            stream.write(struct.pack("<12fH", 0, 0, 0, *(value for p in triangle for value in p), 0))


def section_horizon(x, y, depth):
    """Shared boundaries between illustrative soil layers, in millimetres."""
    return -depth + 56 * math.sin(x / 335 + y / 560) + 23 * math.sin(x / 148 - y / 191)


def erode_cut_face(triangles):
    """Shape the exposed face and taper the change into the undisturbed surface."""
    def point(x, y, z):
        exposure = max(0, min(1, (1650 - y) / 1260))
        recess = 145 * math.exp(-(x / 900)**2) + 32 * math.sin(x / 103 + z / 157)
        edge = math.sin(x / 330) * math.cos(z / 230) * 35
        return x + edge * exposure, y + exposure * recess, z
    return [tuple(point(*vertex) for vertex in triangle) for triangle in triangles]


def flow_pose(phase):
    phase %= 1
    handle_degrees = 30 * math.cos(2 * math.pi * phase)
    delivery_frame = min(3, int(phase * 8)) if phase < .5 else None
    return handle_degrees, delivery_frame


def jet_point(seconds):
    """Centimetres along the visible outlet trajectory for the nominal 8.5 L/min case."""
    return (-27.43 - 20 * seconds, 0, 75.36 - 3.5 * seconds - 490.5 * seconds**2)


def jet_radius(seconds):
    """Jet radius in centimetres from continuity until the stream breaks up."""
    delivery_rate = 2 * 8.48 * 1000 / 60  # cm³/s over the delivery half-cycle
    speed = math.hypot(20, 3.5 + 981 * seconds)
    return math.sqrt(delivery_rate / (math.pi * speed))
