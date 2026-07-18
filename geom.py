"""Procedural geometry for the arena, enemies, projectiles and HUD primitives.

Everything is generated in code from Panda3D primitives (GeomVertexData /
GeomTriangles, CardMaker, LineSegs) with flat per-face colors. No external
models, textures, fonts, sounds, or images are loaded anywhere in the project.

Each builder returns a fresh NodePath; the caller reparents and positions it.
Boxes and the like get a small per-face brightness ramp so solid-colored solids
still read as 3D under flat lighting.
"""

import math

from panda3d.core import (
    Geom, GeomNode, GeomTriangles, GeomVertexData, GeomVertexFormat,
    GeomVertexWriter, NodePath, LineSegs, Vec3,
)

_FORMAT = GeomVertexFormat.getV3n3c4()


def _shade(color, factor):
    r, g, b, a = color
    return (min(1.0, r * factor), min(1.0, g * factor), min(1.0, b * factor), a)


class _Mesh:
    """Accumulates vertices/triangles into a single Geom and wraps it in a NodePath."""

    def __init__(self, name):
        self.name = name
        self.vdata = GeomVertexData(name, _FORMAT, Geom.UHStatic)
        self.vw = GeomVertexWriter(self.vdata, "vertex")
        self.nw = GeomVertexWriter(self.vdata, "normal")
        self.cw = GeomVertexWriter(self.vdata, "color")
        self.tris = GeomTriangles(Geom.UHStatic)
        self.n = 0

    def _v(self, p, normal, color):
        self.vw.addData3(p[0], p[1], p[2])
        self.nw.addData3(normal[0], normal[1], normal[2])
        self.cw.addData4(color[0], color[1], color[2], color[3])
        self.n += 1
        return self.n - 1

    def add_tri(self, p0, p1, p2, normal, color):
        a = self._v(p0, normal, color)
        b = self._v(p1, normal, color)
        c = self._v(p2, normal, color)
        self.tris.addVertices(a, b, c)

    def add_quad(self, p0, p1, p2, p3, normal, color):
        a = self._v(p0, normal, color)
        b = self._v(p1, normal, color)
        c = self._v(p2, normal, color)
        d = self._v(p3, normal, color)
        self.tris.addVertices(a, b, c)
        self.tris.addVertices(a, c, d)

    def node(self):
        geom = Geom(self.vdata)
        geom.addPrimitive(self.tris)
        gnode = GeomNode(self.name)
        gnode.addGeom(geom)
        return NodePath(gnode)


def _box_into(mesh, cx, cy, cz, sx, sy, sz, color):
    """Append an axis-aligned box (full sizes sx,sy,sz) centered at (cx,cy,cz)."""
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    # 8 corners
    x0, x1 = cx - hx, cx + hx
    y0, y1 = cy - hy, cy + hy
    z0, z1 = cz - hz, cz + hz
    top = _shade(color, 1.18)
    bottom = _shade(color, 0.55)
    side = _shade(color, 0.9)
    front = _shade(color, 1.0)
    # top (+z) / bottom (-z)
    mesh.add_quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (0, 0, 1), top)
    mesh.add_quad((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0), (0, 0, -1), bottom)
    # +y / -y
    mesh.add_quad((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), (0, 1, 0), side)
    mesh.add_quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (0, -1, 0), front)
    # +x / -x
    mesh.add_quad((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (1, 0, 0), side)
    mesh.add_quad((x0, y1, z1), (x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (-1, 0, 0), side)


def make_box(name, sx, sy, sz, color):
    mesh = _Mesh(name)
    _box_into(mesh, 0, 0, 0, sx, sy, sz, color)
    return mesh.node()


def make_floor(name, half_x, min_y, max_y, color):
    mesh = _Mesh(name)
    mesh.add_quad(
        (-half_x, min_y, 0), (half_x, min_y, 0),
        (half_x, max_y, 0), (-half_x, max_y, 0),
        (0, 0, 1), color,
    )
    return mesh.node()


def make_grid(name, half_x, min_y, max_y, color, step=2.0):
    """Floor grid lines for depth/scale reference (built from LineSegs)."""
    ls = LineSegs(name)
    ls.setColor(color[0], color[1], color[2], color[3])
    ls.setThickness(1.2)
    x = -half_x
    while x <= half_x + 0.001:
        ls.moveTo(x, min_y, 0.01)
        ls.drawTo(x, max_y, 0.01)
        x += step
    y = min_y
    while y <= max_y + 0.001:
        ls.moveTo(-half_x, y, 0.01)
        ls.drawTo(half_x, y, 0.01)
        y += step
    return NodePath(ls.create())


def make_walls(name, half_x, min_y, max_y, height, thick, color):
    """Four perimeter walls; inner faces sit exactly on the arena bounds."""
    mesh = _Mesh(name)
    span_y = max_y - min_y
    cy = (min_y + max_y) * 0.5
    hz = height * 0.5
    # +x wall (inner face at +half_x): center at half_x + thick/2
    _box_into(mesh, half_x + thick * 0.5, cy, hz, thick, span_y + 2 * thick, height, color)
    _box_into(mesh, -half_x - thick * 0.5, cy, hz, thick, span_y + 2 * thick, height, color)
    # +y wall (inner face at max_y)
    _box_into(mesh, 0, max_y + thick * 0.5, hz, 2 * half_x + 2 * thick, thick, height, color)
    _box_into(mesh, 0, min_y - thick * 0.5, hz, 2 * half_x + 2 * thick, thick, height, color)
    return mesh.node()


def make_disc(name, radius, color, segs=40, z=0.02):
    """Flat filled disc on the floor (triangle fan)."""
    mesh = _Mesh(name)
    center = (0, 0, z)
    for i in range(segs):
        a0 = (i / segs) * 2 * math.pi
        a1 = ((i + 1) / segs) * 2 * math.pi
        p0 = (radius * math.cos(a0), radius * math.sin(a0), z)
        p1 = (radius * math.cos(a1), radius * math.sin(a1), z)
        mesh.add_tri(center, p0, p1, (0, 0, 1), color)
    return mesh.node()


def make_ring(name, radius, color, segs=48, width=0.18, z=0.03):
    """Flat annulus (warning outline) on the floor."""
    mesh = _Mesh(name)
    inner = radius - width
    for i in range(segs):
        a0 = (i / segs) * 2 * math.pi
        a1 = ((i + 1) / segs) * 2 * math.pi
        o0 = (radius * math.cos(a0), radius * math.sin(a0), z)
        o1 = (radius * math.cos(a1), radius * math.sin(a1), z)
        i0 = (inner * math.cos(a0), inner * math.sin(a0), z)
        i1 = (inner * math.cos(a1), inner * math.sin(a1), z)
        mesh.add_quad(i0, o0, o1, i1, (0, 0, 1), color)
    return mesh.node()


def make_uv_sphere(name, radius, color, slices=16, stacks=10):
    mesh = _Mesh(name)
    for st in range(stacks):
        phi0 = math.pi * (st / stacks)
        phi1 = math.pi * ((st + 1) / stacks)
        z0, r0 = radius * math.cos(phi0), radius * math.sin(phi0)
        z1, r1 = radius * math.cos(phi1), radius * math.sin(phi1)
        for sl in range(slices):
            t0 = 2 * math.pi * (sl / slices)
            t1 = 2 * math.pi * ((sl + 1) / slices)
            p00 = (r0 * math.cos(t0), r0 * math.sin(t0), z0)
            p01 = (r0 * math.cos(t1), r0 * math.sin(t1), z0)
            p10 = (r1 * math.cos(t0), r1 * math.sin(t0), z1)
            p11 = (r1 * math.cos(t1), r1 * math.sin(t1), z1)

            def nrm(p):
                m = math.sqrt(p[0] * p[0] + p[1] * p[1] + p[2] * p[2]) or 1.0
                return (p[0] / m, p[1] / m, p[2] / m)
            mesh.add_quad(p00, p01, p11, p10, nrm(p00), color)
    return mesh.node()


def make_cylinder(name, radius, height, color, segs=20):
    """Upright cylinder, base at z=0, top at z=height."""
    mesh = _Mesh(name)
    top = _shade(color, 1.18)
    side = _shade(color, 0.92)
    for i in range(segs):
        a0 = 2 * math.pi * (i / segs)
        a1 = 2 * math.pi * ((i + 1) / segs)
        c0 = (radius * math.cos(a0), radius * math.sin(a0))
        c1 = (radius * math.cos(a1), radius * math.sin(a1))
        # side
        mesh.add_quad((c0[0], c0[1], 0), (c1[0], c1[1], 0),
                      (c1[0], c1[1], height), (c0[0], c0[1], height),
                      (math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0), side)
        # top cap
        mesh.add_tri((0, 0, height), (c0[0], c0[1], height), (c1[0], c1[1], height),
                     (0, 0, 1), top)
    return mesh.node()


def make_cone(name, radius, height, color, segs=20):
    """Upright cone, base radius at z=0, apex at z=height."""
    mesh = _Mesh(name)
    side = _shade(color, 1.0)
    base = _shade(color, 0.6)
    apex = (0, 0, height)
    for i in range(segs):
        a0 = 2 * math.pi * (i / segs)
        a1 = 2 * math.pi * ((i + 1) / segs)
        c0 = (radius * math.cos(a0), radius * math.sin(a0), 0)
        c1 = (radius * math.cos(a1), radius * math.sin(a1), 0)
        nx, ny = math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2)
        mesh.add_tri(c0, c1, apex, (nx, ny, 0.5), side)
        mesh.add_tri((0, 0, 0), c1, c0, (0, 0, -1), base)
    return mesh.node()


def make_octahedron(name, rx, ry, rz, color):
    """Vertical diamond / bipyramid (distinct spiky silhouette)."""
    mesh = _Mesh(name)
    top = (0, 0, rz)
    bot = (0, 0, -rz)
    ring = [(rx, 0, 0), (0, ry, 0), (-rx, 0, 0), (0, -ry, 0)]
    for i in range(4):
        a = ring[i]
        b = ring[(i + 1) % 4]
        na = ((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5, rz * 0.5)
        nb = ((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5, -rz * 0.5)
        mesh.add_tri(a, b, top, na, _shade(color, 1.1))
        mesh.add_tri(b, a, bot, nb, _shade(color, 0.7))
    return mesh.node()


def make_bar(name, width, height, depth, color):
    """Tall rectangular bar (a magenta wall element). Base at z=0."""
    mesh = _Mesh(name)
    _box_into(mesh, 0, 0, height * 0.5, width, depth, height, color)
    return mesh.node()


def make_crosshair(name, color, size=0.022, gap=0.010):
    """Centered crosshair built from LineSegs (lives in aspect2d / render2d)."""
    ls = LineSegs(name)
    ls.setColor(color[0], color[1], color[2], color[3])
    ls.setThickness(2.0)
    ls.moveTo(-size - gap, 0, 0); ls.drawTo(-gap, 0, 0)
    ls.moveTo(gap, 0, 0); ls.drawTo(size + gap, 0, 0)
    ls.moveTo(0, 0, -size - gap); ls.drawTo(0, 0, -gap)
    ls.moveTo(0, 0, gap); ls.drawTo(0, 0, size + gap)
    return NodePath(ls.create())
