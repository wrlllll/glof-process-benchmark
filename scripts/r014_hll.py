"""Independent finite-volume SWE implementation. No imports from the reference solver."""

from math import sqrt, cos, cosh, pi
from numba import njit
import numpy as np

G = 9.81
DRY = 1.0e-10


@njit(cache=True, inline="always")
def limited(a, b):
    if a * b <= 0:
        return 0.0
    return 0.5 * (a if abs(a) < abs(b) else b)


@njit(cache=True, inline="always")
def hll(a, u, b, v):
    # Depths are cut at the higher bed elevation. Dry fronts use rarefaction speeds.
    if a <= 0 and b <= 0:
        return 0.0, 0.0, 0.0
    c, d = sqrt(G * a), sqrt(G * b)
    if b <= 0:
        lo, hi = u - c, u + 2 * c
    elif a <= 0:
        lo, hi = v - 2 * d, v + d
    else:
        lo, hi = min(u - c, v - d), max(u + c, v + d)
    speed = max(abs(lo), abs(hi))
    fl, fr = a * u, b * v
    ml, mr = fl * u + 0.5 * G * a * a, fr * v + 0.5 * G * b * b
    if lo >= 0:
        return fl, ml, speed
    if hi <= 0:
        return fr, mr, speed
    return (
        (hi * fl - lo * fr + lo * hi * (b - a)) / (hi - lo),
        (hi * ml - lo * mr + lo * hi * (fr - fl)) / (hi - lo),
        speed,
    )


@njit(cache=True)
def advance(h, q, z, dt_dx, second, in_h, in_q, wall, open_end, face, out_h, out_q, vel, dry):
    n = len(h)
    for i in range(n):
        vel[i] = q[i] / h[i] if h[i] > dry else 0.0
    # Reconstruct free surface and velocity at both faces of fully wet cells.
    # Piecewise constant local bed. Hydrostatic pressure corrections differ by side.
    left_h, left_u, left_z = (h[0], -vel[0], z[0]) if wall else (in_h, in_q / in_h, 0.0)
    maxspeed = measured = mass = 0.0
    previous_f = previous_m = 0.0
    for j in range(n + 1):
        dh = du = 0.0
        if j < n:
            if second and 0 < j < n - 1 and min(h[j - 1], h[j], h[j + 1]) > dry:
                e = h[j] + z[j]
                dh = limited(e - (h[j - 1] + z[j - 1]), h[j + 1] + z[j + 1] - e)
                dh = max(-0.5 * h[j], min(0.5 * h[j], dh))
                du = limited(vel[j] - vel[j - 1], vel[j + 1] - vel[j])
            right_z = z[j]
            right_h = h[j] - dh
            right_u = vel[j] - du
        else:
            right_h, right_z = left_h, left_z
            right_u = left_u if open_end else -left_u
        a = max(0.0, left_h - max(0.0, right_z - left_z))
        b = max(0.0, right_h - max(0.0, left_z - right_z))
        f, m, s = hll(a, left_u, b, right_u)
        maxspeed = max(maxspeed, s)
        if j == 0:
            f = 0.0 if wall else in_q
        else:
            if j == n and not open_end:
                f = 0.0
            d = h[j - 1] + dt_dx * (previous_f - f)
            momentum = q[j - 1] + dt_dx * (previous_m - (m + 0.5 * G * (left_h * left_h - a * a)))
            if d < -1e-12 or not np.isfinite(d + momentum):
                raise ArithmeticError("Nonphysical stage")
            out_h[j - 1] = max(0.0, d)
            out_q[j - 1] = momentum if d > dry else 0.0
            mass += out_h[j - 1]
        if j == face:
            measured = f
        if j < n:
            previous_f = f
            previous_m = m + 0.5 * G * (right_h * right_h - b * b)
            left_h = h[j] + dh
            left_u = vel[j] + du
            left_z = right_z
    return measured, maxspeed * dt_dx, f, mass


@njit(cache=True)
def inlet(t, centers, uk, amplitude=0.08, width=0.4):
    if uk:
        speed = sqrt(G * 0.6)
        eta = 0.1 / cosh(sqrt(0.3 / 0.5) * speed * (t - 4.0)) ** 2 if t < 8 else 0.0
        return 0.5 + eta, speed * eta, t >= 8.0
    elevation = 0.0
    for center in centers:
        phase = (t - center) / width
        if abs(phase) < 0.5:
            elevation += (amplitude * 0.5) * (1.0 + cos(2 * pi * phase))
    depth = 0.3 + elevation
    return depth, 2.0 * depth * (sqrt(G * depth) - sqrt(G * 0.3)), False


@njit(cache=True, nogil=True)
def integrate(
    h,
    q,
    z,
    dx,
    rate,
    count,
    face,
    centers,
    order,
    gauges,
    uk=False,
    closed=False,
    dry=DRY,
    stations=False,
    amplitude=0.08,
    width=0.4,
):
    if not 0 < dry < 1e-4:
        raise ValueError("Invalid dry cutoff")
    if order != 1 and order != 2:
        raise ValueError("Expected order 1 or 2")
    if len(h) != len(q) or len(h) != len(z) or not 0 < face < len(h):
        raise ValueError("Invalid domain")
    for pos in gauges:
        if pos / dx < 0.5 or pos / dx >= len(h) - 0.5:
            raise ValueError("Gauge outside domain")
    dt = 1.0 / rate
    ratio = dt / dx
    h = h.copy()
    q = q.copy()
    a, b, c, d, u = [np.empty_like(h) for _ in range(5)]
    log = np.empty((count, 1 + len(gauges) * (2 if stations else 1)))
    initial = np.sum(h) * dx
    added = lost = cfl = error = edge = 0.0
    for k in range(count):
        state, flow, reflect = inlet((k + 0.5) * dt, centers, uk, amplitude, width)
        if closed:
            reflect = True
            flow = 0.0
        added += dt * flow
        f, s, out, mass = advance(
            h, q, z, ratio, order == 2, state, flow, reflect, uk, face, a, b, u, dry
        )
        cfl = max(cfl, s)
        if order == 2:
            f2, s2, out2, _ = advance(
                a, b, z, ratio, True, state, flow, reflect, uk, face, c, d, u, dry
            )
            f = 0.5 * (f + f2)
            out = 0.5 * (out + out2)
            cfl = max(cfl, s2)
            mass = 0.0
            for j in range(len(h)):
                a[j] = 0.5 * (h[j] + c[j])
                b[j] = 0.5 * (q[j] + d[j]) if a[j] > dry else 0.0
                mass += a[j]
        h, a = a, h
        q, b = b, q
        lost += dt * out
        error = max(error, abs(mass * dx - initial - added + lost))
        edge = max(edge, h[-1])
        if cfl > 0.5:
            raise ArithmeticError("Wave CFL above 0.5")
        log[k, 0] = f * 1000
        for j in range(len(gauges)):
            pos = gauges[j] / dx - 0.5
            i = int(pos)
            part = pos - i
            if stations:
                # Surface displacement in mm and signed unit discharge in L/s/m.
                e0 = h[i] + z[i] - 0.30
                e1 = h[i + 1] + z[i + 1] - 0.30
                log[k, 1 + 2 * j] = 1000.0 * ((1 - part) * e0 + part * e1)
                log[k, 2 + 2 * j] = 1000.0 * ((1 - part) * q[i] + part * q[i + 1])
                continue
            offset = 0.0 if j == 4 else 0.5
            val0 = h[i] + (z[i] if j != 4 else 0.0) - offset
            val1 = h[i + 1] + (z[i + 1] if j != 4 else 0.0) - offset
            log[k, j + 1] = 1000.0 * ((1 - part) * val0 + part * val1)
    return log, cfl, error, added, lost, edge, h, q
