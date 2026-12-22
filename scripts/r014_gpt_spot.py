"""Post-hoc isolated checks of a parent and two chart outcomes."""

import argparse, subprocess, shutil
from pathlib import Path
from r014_gpt import OUT, MODEL, packed, call, save, load
from r014_update import design


def selected():
    return [
        p for p in packed(False) if p[0][0]["mode"] == "chart" and p[0][0]["key"] in ("2", "7", "8")
    ]


def validate(rows, complete=True):
    samples = selected()
    if len(rows) > len(samples) or (complete and len(rows) != len(samples)):
        raise ValueError("Wrong subset size")
    for row, ([meta], _, _, _) in zip(rows, samples):
        if any(row[k] != v for k, v in meta.items()) or row["answer"] not in ("Yes", "No", "Unknown"):
            raise ValueError("Wrong sample")
    if rows and len({(r["model"], r["version"]) for r in rows}) != 1:
        raise ValueError("Mixed versions")


def run(dest, model):
    exe = shutil.which("codex")
    if not exe:
        raise RuntimeError("Codex CLI required")
    version = subprocess.check_output([exe, "--version"], text=True).strip()
    rows = load(dest) if dest.exists() else []
    validate(rows, False)
    if rows and (rows[0]["model"], rows[0]["version"]) != (model, version):
        raise ValueError("Use a new destination")
    for [meta], text, images, keys in selected()[len(rows) :]:
        answers, n = call(exe, model, text, images, keys)
        rows.append(dict(**meta, model=model, version=version, notices=n, answer=answers[0]))
        save(dest, rows)
        print(len(rows), flush=True)
    return rows


def correct(rows):
    validate(rows)
    labels = design()
    return sum(r["answer"] == labels[int(r["key"])]["target"] for r in rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    p.add_argument("--model", default=MODEL)
    p.add_argument("--dest", type=Path, default=OUT)
    args = p.parse_args()
    path = args.dest / "gpt_spot.csv"
    results = run(path, args.model) if args.live else load(path)
    print(correct(results), "of", len(results))
