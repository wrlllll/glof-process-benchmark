"""Additional joint-reading probe after the initial last-reading diagnostic."""

from argparse import ArgumentParser
from pathlib import Path
import numpy as np
from r014_update import BANK, library, resolve, write, read
from r014_update_pilot import prompt, observations


def design():
    waves, labels = library()
    rows = []
    for times in [(1800,), (3200,), (1800, 3200), (3200, 1800)]:
        data = np.rint(100 * waves[:, list(times)]).astype(int)
        for obs in sorted(set(map(tuple, data))):
            ids = np.flatnonzero(np.all(data == np.array(obs), axis=1))
            rows.append(
                dict(
                    key=len(rows),
                    slope=6,
                    times_ms="_".join(map(str, times)),
                    values_centi_mm="_".join(map(str, obs)),
                    support="_".join(str(BANK[i]) for i in ids),
                    target=resolve(labels[6, BANK[i]] for i in ids),
                )
            )
    return rows


def requests():
    for row in design():
        obs = observations(row)
        for mode in ("text", "chart"):
            text = prompt(6, obs, mode, 0, 0, "decide")
            yield row["key"], obs, mode, 0, 0, "decide", text
            yield row["key"], obs, mode, 0, 0, "unlisted", text.split(" Answer with one word")[
                0
            ] + " Answer with one word."


def scores():
    from r014_update_pilot import chart
    import hashlib

    rows = design()
    logs = read("joint_logits")
    prompts = list(requests())
    if len(logs) != len(prompts):
        raise ValueError("Missing request")
    for r, (i, obs, mode, rev, rot, task, text) in zip(logs, prompts):
        im = chart(obs).tobytes() if mode == "chart" else b""
        if (r["key"], r["mode"], r["task"], r["sha256"]) != (
            str(i),
            mode,
            task,
            hashlib.sha256(text.encode() + im).hexdigest(),
        ):
            raise ValueError("Prompt mismatch")
        scores = [float(r[k]) for k in ("Yes", "No", "Unknown")]
        if not np.isfinite(scores).all() or scores.count(max(scores)) != 1:
            raise ValueError("Invalid score")
        rows[i][mode + "_" + task] = ("Yes", "No", "Unknown")[np.argmax(scores)]
    return rows


if __name__ == "__main__":
    from r014_update_pilot import infer

    p = ArgumentParser()
    p.add_argument("--folder", type=Path)
    args = p.parse_args()
    if args.folder:
        infer(args.folder, 5, requests, "joint_logits")
    write("joint", scores())
