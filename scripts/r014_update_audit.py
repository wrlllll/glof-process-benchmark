"""Re-score the frozen local pilot, independently reconstruct every displayed input."""

import hashlib
import numpy as np
from r014_update import read, write, design, separations, LEVELS, library, BANK, resolve
from r014_update_pilot import requests, chart, observations


def compare_rows(expected, actual):
    if len(expected) != len(actual):
        raise ValueError("Row count mismatch")
    for a, b in zip(expected, actual):
        if set(a) != set(b):
            raise ValueError("Wrong columns")
        for key, v in a.items():
            if isinstance(v, (float, np.floating)):
                if not abs(float(b[key]) - v) < 1e-9:
                    raise ValueError(key)
            elif str(v) != b[key]:
                raise ValueError(key)


def last_only(row):
    waves, labels = library()
    obs = observations(row)[-1:]
    return resolve(
        labels[row["slope"], g]
        for i, g in enumerate(BANK)
        if all(round(waves[i, t] * 100) == v for t, v in obs)
    )


def scores(base, pilot):
    variants = {}
    seen = {}
    expected = list(requests())
    if len(pilot) != len(expected):
        raise ValueError("Incomplete pilot")
    for r, (key, obs, mode, rev, rot, task, text) in zip(pilot, expected):
        if [r[k] for k in ("key", "mode", "rev", "rot", "task")] != [
            str(key),
            mode,
            str(rev),
            str(rot),
            task,
        ]:
            raise ValueError("Misaligned inputs")
        raw = b"" if mode == "text" else chart(obs, mode == "masked").tobytes()
        sha = hashlib.sha256(text.encode() + raw).hexdigest()
        values = tuple(float(r[k]) for k in LEVELS)
        if (
            sha != r["sha256"]
            or not np.isfinite(values).all()
            or seen.setdefault(sha, values) != values
        ):
            raise ValueError("Request or score mismatch")
        logits = values if task == "decide" else values[:2]
        if logits.count(max(logits)) != 1:
            raise ValueError("Tied logits")
        variants.setdefault((task, mode, rev, rot), {})[key] = LEVELS[np.argmax(logits)]
    y = {r["key"]: r["target"] for r in base}
    changes = [
        (r["parent"], r["key"]) for r in base if r["parent"] != "" and y[r["parent"]] != r["target"]
    ]
    steady = [
        (r["parent"], r["key"]) for r in base if r["parent"] != "" and y[r["parent"]] == r["target"]
    ]
    control = [(r["parent"], r["key"]) for r in base if r["probe"] == "common"]

    def paired(p, edges):
        return sum(p[i] == y[i] and p[j] == y[j] for i, j in edges)

    def summary(p, mode, rev=0, rot=0):
        return dict(
            mode=mode,
            rev=rev,
            rot=rot,
            correct=sum(p[i] == a for i, a in y.items()),
            **{"hit_" + a: sum(p[i] == a == y[i] for i in y) for a in LEVELS},
            **{"pred_" + a: sum(p[i] == a for i in y) for a in LEVELS},
            changed_both=paired(p, changes),
            changed_n=len(changes),
            steady_both=paired(p, steady),
            steady_n=len(steady),
            common_flips=sum(p[i] != p[j] for i, j in control),
            common_n=len(control),
        )

    results = [summary(dict.fromkeys(y, a), "always_" + a) for a in LEVELS]
    last = {r["key"]: last_only(r) for r in base}
    results.extend([summary(last, "last"), summary(y, "lookup")])
    diagnostics = []
    predictions = [dict(key=i, target=y[i], last=last[i]) for i in y]
    for mode in ("text", "chart"):
        versions = []
        for rev in (0, 1):
            for rot in range(3):
                p = variants["decide", mode, rev, rot]
                results.append(summary(p, mode, rev, rot))
                versions.append(p)
        primary = versions[0]
        masked = variants["decide", "masked", 0, 0]
        reading = variants["read", mode, 0, 0]
        truth = {
            r["key"]: "Yes" if observations(r)[-1][1] > 6000 else "No"
            for r in base
            if observations(r)
        }
        for i in y:
            predictions[i].update(
                {
                    mode: primary[i],
                    mode + "_consistent": int(len({p[i] for p in versions}) == 1),
                    "masked": masked[i],
                    "read_target": truth.get(i, ""),
                    mode + "_read": reading.get(i, ""),
                }
            )
        diagnostics.append(
            dict(
                mode=mode,
                consistent=sum(len({p[i] for p in versions}) == 1 for i in y),
                all_correct=sum(all(p[i] == y[i] for p in versions) for i in y),
                n=len(y),
                reversed_diff=sum(primary[i] != versions[3][i] for i in y),
                masked_diff=sum(primary[i] != masked[i] for i in truth) if mode == "chart" else "",
                read_correct=sum(reading[i] == v for i, v in truth.items()),
                read_n=len(truth),
                read_yes=sum(reading[i] == v == "Yes" for i, v in truth.items()),
                yes_n=sum(v == "Yes" for v in truth.values()),
                read_no=sum(reading[i] == v == "No" for i, v in truth.items()),
                no_n=sum(v == "No" for v in truth.values()),
            )
        )
    return results, diagnostics, predictions


def audit():
    base = design()
    compare_rows(base, read("cases"))
    compare_rows(separations(), read("placement"))
    return scores(base, read("pilot"))


if __name__ == "__main__":
    for name, rows in zip(("scores", "diagnostics", "predictions"), audit()):
        write(name, rows)
