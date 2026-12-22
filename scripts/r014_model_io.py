"""Prepare label-free questions for later inference and score keyed model outputs offline."""

from argparse import ArgumentParser
import json
from pathlib import Path
from r014_gpt import items, save, score


def export(folder):
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "requests.jsonl").open("w", encoding="utf8", newline="") as fp:
        for meta, text, image in items():
            image_name = None
            if image is not None:
                image_name = meta["sha256"] + ".png"
                image.save(folder / image_name)
            payload = dict(id=meta["sha256"], text=text, image=image_name)
            fp.write(json.dumps(payload, ensure_ascii=False) + "\n")


def evaluate(path, model):
    answers = {}
    for line in path.read_text("utf8").splitlines():
        r = json.loads(line)
        if set(r) != {"id", "answer"} or r["id"] in answers:
            raise ValueError("Bad record or repeated id")
        answers[r["id"]] = r["answer"]
    rows = []
    for meta, _, _ in items():
        digest = meta["sha256"]
        if digest not in answers:
            raise ValueError("Missing answer")
        rows.append(
            dict(
                **meta,
                answer=answers.pop(digest),
                model=model,
                version="import",
                request=digest,
                protocol="single",
            )
        )
    if answers:
        raise ValueError("Unknown id")
    return score(rows)


if __name__ == "__main__":
    p = ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--answers", type=Path, help="One JSON object with id and answer per line")
    p.add_argument("--model")
    a = p.parse_args()
    if a.answers:
        if not a.model:
            p.error("--model needed to score")
        save(a.folder / "scores.csv", evaluate(a.answers, a.model))
    else:
        export(a.folder)
