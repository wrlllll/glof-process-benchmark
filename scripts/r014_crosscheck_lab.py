"""UKCRF external comparison, same approximate boundary as the published project baseline."""

from concurrent.futures import ThreadPoolExecutor
from itertools import product
from argparse import ArgumentParser
import numpy as np
from r014_crosscheck import OUT, save, read
from r014_hll import integrate

GAUGES = np.array([8.33, 10.33, 12.33, 14.83, 16.92])


def flume(job):
    n, order = job
    x = (np.arange(23 * n) + 0.5) / n
    # Follow the previous experiment geometry. Do not fit timing or roughness to gauges.
    start = 16.455 + 2.18 * (0.617 - 0.40625)
    stop = start + 0.215
    bed = np.clip((x - 8.33) / 20, 0.0, 0.617)
    bed[x > 16.455] = np.minimum(0.617, 0.40625 + (x[x > 16.455] - 16.455) / 2.18)
    bed[x > stop] = 0.617 - np.minimum(x[x > stop] - stop, 0.215) / 2.18
    h = np.maximum(0.0, 0.5 - bed)
    rate = 8 * n
    log, cfl, err, added, lost, edge, _, _ = integrate(
        h,
        np.zeros_like(h),
        bed,
        1 / n,
        rate,
        40 * rate,
        round(n * stop),
        np.empty(0),
        order,
        GAUGES,
        True,
    )
    if not (cfl < 0.5 and err < 1e-10 and np.isfinite(log).all()):
        raise ValueError(job)
    take = np.arange(1, 4001) * (rate // 100) - 1
    volume = np.cumsum(log[:, 0]) / rate
    stats = dict(
        n=n,
        order=order,
        cfl=cfl,
        error=err,
        inlet=added,
        outlet=lost,
        main_Lm=volume[14 * rate - 1],
        net_Lm=volume[-1],
        reference_Lm=30.6,
        relative=volume[-1] / 30.6 - 1,
    )
    return stats, log[take, 1:]


def score(stats, data):
    gauges = np.genfromtxt(OUT.parent / "transfer" / "uk_fig17.csv", delimiter=",", names=True)
    grid = np.arange(1, 4001) / 100.0
    result = []
    for j, site in enumerate(GAUGES):
        ref = gauges[gauges["x_m"] == site]
        y = np.interp(grid, ref["t_s"], ref["mm"])
        yhat = data[:, j]
        for name, mask in [("main", grid <= 14), ("late", grid > 20), ("all", grid > 0)]:
            obs = y[mask]
            pred = yhat[mask]
            t = grid[mask]
            result.append(
                dict(
                    n=stats["n"],
                    order=stats["order"],
                    site=site,
                    period=name,
                    observed_mm=obs.max(),
                    predicted_mm=pred.max(),
                    observed_s=t[np.argmax(obs)],
                    predicted_s=t[np.argmax(pred)],
                    rmse_mm=np.mean((pred - obs) ** 2) ** 0.5,
                )
            )
    return result


def summarize():
    metrics = read("lab")
    scores = []
    for r in metrics:
        n, o = int(r["n"]), int(r["order"])
        matrix = np.loadtxt(OUT / f"lab_{n}_{o}.csv", delimiter=",", skiprows=1)
        if matrix.shape != (4000, 6) or not np.isfinite(matrix).all():
            raise ValueError("Missing gauge data")
        np.testing.assert_allclose(matrix[:, 0], np.arange(1, 4001) / 100, rtol=0, atol=1e-9)
        scores += score(r, matrix[:, 1:])
    return scores


def timing(metrics, scores):
    """Compare differences of station peak times without moving either waveform."""
    legacy = read("../transfer/uk_gauges")
    base = read("../transfer/uk_metrics")
    result = []
    for n, order in product((100, 200, 400), (0, 1, 2)):
        if order:
            (lab,) = [r for r in metrics if (int(r["n"]), int(r["order"])) == (n, order)]
            waves = [
                r
                for r in scores
                if (int(r["n"]), int(r["order"])) == (n, order) and r["period"] == "main"
            ]
            sites = {
                float(r["site"]): [
                    float(r[k]) for k in ["observed_s", "predicted_s", "observed_mm", "predicted_mm"]
                ]
                for r in waves
            }
        else:
            (lab,) = [r for r in base if r["model"] == "SWE" and float(r["dx"]) == 1 / n]
            waves = [
                r
                for r in legacy
                if r["model"] == "SWE" and float(r["dx"]) == 1 / n and r["window"] == "main"
            ]
            sites = {
                float(r["site_m"]): [
                    float(r[k]) for k in ["ref_t", "pred_t", "ref_peak_mm", "pred_peak_mm"]
                ]
                for r in waves
            }
        if set(sites) != set(GAUGES) or len(waves) != 5:
            raise ValueError("Missing or duplicate gauge")
        observed, predicted, h_ref, h = sites[16.92]
        t0, t1 = sites[8.33][:2]
        t2, t3 = sites[14.83][:2]
        result.append(
            dict(
                method=["LLF", "HLL1", "HLL2"][order],
                n=n,
                crest_mm=h,
                ref_mm=h_ref,
                net_Lm=float(lab["net_Lm"]),
                ref_Lm=float(lab["reference_Lm" if order else "ref_Lm"]),
                toe_error=t1 - t0,
                crest_error=predicted - observed,
                lag=predicted - t1,
                ref_lag=observed - t0,
                last_lag=predicted - t3,
                ref_last_lag=observed - t2,
            )
        )
    return result


def simulate(workers):
    labs = []
    with ThreadPoolExecutor(workers) as pool:
        for stats, data in pool.map(flume, product((100, 200, 400), (1, 2))):
            labs.append(stats)
            n, o = stats["n"], stats["order"]
            np.savetxt(
                OUT / f"lab_{n}_{o}.csv",
                np.column_stack((np.arange(1, 4001) / 100, data)),
                delimiter=",",
                header="time_s,g1_mm,g2_mm,g3_mm,g4_mm,crest_mm",
                comments="",
                fmt="%.10g",
            )
            print(n, o, round(stats["net_Lm"], 3), flush=True)
    save("lab", labs)


if __name__ == "__main__":
    p = ArgumentParser()
    p.add_argument("--simulate", action="store_true")
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    if args.simulate:
        simulate(args.workers)
    scores = summarize()
    save("gauges", scores)
    save("timing", timing(read("lab"), scores))
