"""R014 development control. 1-D long waves, not an NTNU or GLOF reproduction.
Hydrostatic reconstruction (Audusse et al., 2004) with local Lax-Friedrichs flux.
SI units, unit span. No erosion, dispersion, friction, wave maker or slide model.
"""
from pathlib import Path
import csv
import numpy as np

OUT = Path(__file__).resolve().parents[1] / 'artifacts/benchmark/r014'
G = 9.81
H = 0.30


def pulse(x, centre, width, area):
    return np.where(abs(x-centre) < width/2,
                    area/width*(1+np.cos(2*np.pi*(x-centre)/width)), 0.0)


def initial(dx, freeboard, width):
    x = (np.arange(round(30/dx)) + 0.5)*dx - 18
    # Ramp toe selected by slope 1V:3H. Dry flat apron beyond the downstream control face.
    bed = np.clip(H+freeboard+x/3, 0, H+freeboard)
    h0 = np.maximum(H-bed, 0)
    eta = pulse(x, -4.7, 1.2, .0036) + pulse(x, -9, width, .048)
    h = h0 + eta
    q = 2*h*(np.sqrt(G*(H+eta))-np.sqrt(G*H))
    return x, bed, h, q, h0


def evolve(h, q, bed, dx, end, cfl, face, gauge, record=False, correction=None):
    h, q = h.copy(), q.copy()
    z = np.pad(bed, 1, mode='edge')
    step = np.maximum(z[:-1], z[1:])
    t = vol = back = peak = 0.
    min_depth = h.min()
    trace = []
    m0 = h.sum()*dx
    start_right = h[face:].sum()*dx
    budget_error = 0.
    while t < end:
        u = np.divide(q, h, out=np.zeros_like(q), where=h > 1e-10)
        # Reflect at the remote ends. Check that the apron stays dry at the boundary.
        v = np.r_[-u[0], u, -u[-1]]
        a = np.pad(h, 1, mode='edge')
        left = np.maximum(0, a[:-1]+(z[:-1]-step))
        right = np.maximum(0, a[1:]+(z[1:]-step))
        vl, vr = v[:-1], v[1:]
        speed = np.maximum(abs(vl)+np.sqrt(G*left), abs(vr)+np.sqrt(G*right))
        dt = min(end-t, cfl*dx/max(speed.max(), (abs(u)+np.sqrt(G*h)).max(), 1e-10))
        ql, qr = left*vl, right*vr
        f = .5*(ql+qr-speed*(right-left))
        b = .5*(ql*vl+qr*vr+.5*G*(left**2+right**2)-speed*(qr-ql))
        flux = f[face]
        if record:
            trace.append((t, dt, (h[gauge]-H)*1000, u[gauge], h[face-1]*1000, flux))
        vol += dt*max(flux, 0)
        back -= dt*min(flux, 0)
        peak = max(peak, flux)
        h -= (dt/dx)*np.diff(f)
        q -= (dt/dx)*(np.diff(b) + .5*G*(right[:-1]**2-left[1:]**2))
        min_depth = min(min_depth, h.min())
        if min_depth < -1e-12 or not np.isfinite(h+q).all():
            raise ArithmeticError('unstable step')
        np.maximum(h, 0, out=h)
        q[h <= 1e-10] = 0
        if correction is not None:
            correction(h, q, u)
        t += dt
        budget_error = max(budget_error, abs(h.sum()*dx-m0))
    return h, q, dict(volume_m2=vol, reverse_m2=back, peak_m2s=peak,
                      mass_error_m2=budget_error, min_h_m=min_depth,
                      downstream_error_m2=abs(h[face:].sum()*dx-start_right-vol+back),
                      end_boundary_depth_m=h[-1]), np.array(trace)


def run(dx, freeboard, width, cfl=.42):
    x, bed, h, q, h0 = initial(dx, freeboard, width)
    gauge = int(round(15/dx))
    face = int(round(18.24/dx))
    assert np.isclose(face*dx, 18.24)
    _, _, stats, trace = evolve(h, q, bed, dx, 7., cfl, face, gauge, True)
    stats.update(dx_m=dx, cfl=cfl, freeboard_m=freeboard, width_m=width,
                 excess_m2=sum(h-h0)*dx, gauge_m=x[gauge])
    for threshold in [1e-5, 1e-4, 1e-3]:
        hits = np.flatnonzero(trace[:,5] > threshold)
        stats[f'first_q_gt_{threshold:g}_s'] = trace[hits[0],0] if hits.size else None
    return stats, trace


def verify(dx):
    x, bed, _, _, h0 = initial(dx, .06, 2)
    zero = np.zeros_like(x)
    hr, qr, _, _ = evolve(h0, zero, bed, dx, 1., .42, len(x)//2, 1)
    # Ritter dry bed rarefaction, jump at x=-6 m, no interaction with boundaries.
    h, _, _, _ = evolve(np.where(x < -6, H, 0.), zero, zero, dx, 1., .42, len(x)//2, 1)
    c = np.sqrt(G*H)
    exact = np.clip((2*c-(x+6))/(3*c), 0, 1)**2*H
    return dict(dx_m=dx, rest_h_max_m=max(abs(hr-h0)), rest_q_max_m2s=max(abs(qr)),
                ritter_relative_l1=sum(abs(h-exact))/sum(exact))


def write(name, rows):
    with (OUT/name).open('w', newline='', encoding='utf8') as fp:
        writer = csv.DictWriter(fp, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    write('verification.csv', [verify(dx) for dx in (.04, .02, .01)])
    rows, signals, observed = [], [], []
    for fb in [.02, .04, .06, .08, .10, .12, .14, .16]:
        for width in [1.6, 5.2]:
            stats, trace = run(.02, fb, width)
            rows.append(stats)
            print(fb, width, stats['volume_m2'], stats['peak_m2s'],flush=True)
    write('scan.csv', rows)

    for dx, cfl in [(.04,.42),(.02,.42),(.01,.42),(.01,.25),(.005,.42),(.0025,.42)]:
        for width in (1.6,5.2):
            stats, trace = run(dx,.08,width,cfl)
            signals.append(stats)
            # Fixed presentation grid. Only completed steps at or before each cutoff.
            for t in np.arange(0, 4.01, .1):
                j = np.searchsorted(trace[:,0], t, side='right') - 1
                observed.append(dict(dx_m=dx, cfl=cfl, width_m=width, time_s=round(t,1),
                                     actual_s=trace[j,0], eta_mm=trace[j,2], u_ms=trace[j,3],
                                     displayed_mm=round(trace[j,2])))
            if dx == .01 and cfl == .42:
                np.savetxt(OUT/f'control_{width}.csv', trace, delimiter=',', fmt='%.10g',
                           header='time_s,dt_s,eta_mm,u_ms,h_last_crest_mm,face_q_m2s', comments='')
    write('refinement.csv', signals)
    write('observations.csv', observed)
