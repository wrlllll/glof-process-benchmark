"""Opt-in GPT subject evaluation. Default action only scores archived outputs."""

import argparse, csv, hashlib, json, shutil, subprocess, tempfile
from pathlib import Path
from r014_update import LEVELS, design
from r014_update_pilot import chart, observations, prompt

OUT = Path(__file__).resolve().parents[1] / "artifacts/benchmark/r014/models"
MODEL = "gpt-6.2-sol"
INSTRUCTIONS = (
    "You are a benchmark participant. Use only the supplied conditions and initial image attachments. "
    "Do not call tools, read files, or search. Return only the requested JSON with the specified answer fields."
)
DISABLED = "shell_tool unified_exec view_image apps plugins multi_agent multi_agent_v2 computer_use browser_use browser_use_external code_mode_host workspace_dependencies".split()


def save(path, rows):
    path.parent.mkdir(exist_ok=True, parents=True)
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf8", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)


def load(path):
    with path.open(encoding="utf8") as fp:
        return list(csv.DictReader(fp))


def items():
    for row in design():
        obs = observations(row)
        for mode in ("text", "chart"):
            text = prompt(row["slope"], obs, mode, 0, 0, "decide")
            image = chart(obs) if mode == "chart" else None
            sha = hashlib.sha256(text.encode() + (image.tobytes() if image else b"")).hexdigest()
            yield dict(key=str(row["key"]), mode=mode, sha256=sha), text, image


def parse(events, keys=("answer",)):
    messages = []
    completed = 0
    notices = 0
    for line in events.splitlines():
        event = json.loads(line)
        typ = event["type"]
        if typ == "turn.failed":
            raise ValueError("Unsuccessful turn")
        if typ == "error":
            notices += 1
        if typ == "turn.completed":
            completed += 1
        if "item" in event:
            item = event["item"]
            if item["type"] == "error":
                notices += 1
            elif item["type"] not in ("agent_message", "reasoning"):
                raise ValueError("Unexpected tool event: " + item["type"])
            if typ == "item.completed" and item["type"] == "agent_message":
                messages.append(item["text"])
    if completed != 1 or len(messages) != 1:
        raise ValueError("Incomplete or ambiguous response")
    data = json.loads(messages[0])
    if (
        not isinstance(data, dict)
        or set(data) != set(keys)
        or any(v not in LEVELS for v in data.values())
    ):
        raise ValueError("Invalid model response")
    return [data[k] for k in keys], notices


def call(exe, model, text, images, keys):
    schema = dict(
        type="object",
        properties={k: dict(type="string", enum=list(LEVELS)) for k in keys},
        required=list(keys),
        additionalProperties=False,
    )
    with tempfile.TemporaryDirectory(prefix="r014-") as directory:
        root = Path(directory)
        (root / "schema.json").write_text(json.dumps(schema), "utf8")
        (root / "instructions.txt").write_text(INSTRUCTIONS, "utf8")
        args = [
            exe,
            "exec",
            "--ignore-user-config",
            "--ephemeral",
            "--skip-git-repo-check",
            "--sandbox",
            "read-only",
            "--model",
            model,
            "--cd",
            directory,
            "--json",
            "--output-schema",
            str(root / "schema.json"),
        ]
        config = dict(
            web_search="disabled",
            model_reasoning_effort="low",
            model_instructions_file=str(root / "instructions.txt"),
            project_doc_max_bytes=0,
        )
        config.update({"skills.include_instructions": False, "skills.bundled.enabled": False})
        for k, v in config.items():
            args += ["-c", k + "=" + json.dumps(v)]
        args += ["-c", "mcp_servers={}"]
        for feature in DISABLED:
            args += ["--disable", feature]
        args += ["--enable", "skip_host_skill_discovery"]
        for k, image in enumerate(images):
            path = root / f"input_{k+1:02d}.png"
            image.save(path)
            args += ["--image", str(path)]
        result = subprocess.run(
            args + ["-"],
            input=text,
            text=True,
            encoding="utf8",
            capture_output=True,
            timeout=360,
            cwd=root,
        )
        if result.returncode:
            raise RuntimeError("GPT CLI failed: " + (result.stderr[-400:] or result.stdout[-400:]))
        return parse(result.stdout, keys)


def groups(grouped):
    records = list(items())
    if not grouped:
        for item in records:
            yield [item], item[1], ["answer"]
        return
    for mode in ("text", "chart"):
        part = [item for item in records if item[0]["mode"] == mode]
        keys = [f"q{i+1:02d}" for i in range(len(part))]
        text = "Solve each question independently. Return one JSON object with these keys and one answer per key."
        if mode == "chart":
            text += " Image number i goes with question number i, starting at 1."
        text += "\n\n" + "\n\n".join(k + "\n" + item[1] for k, item in zip(keys, part))
        yield part, text, keys


def packed(grouped):
    for part, text, keys in groups(grouped):
        images = [im for _, _, im in part if im is not None]
        h = hashlib.sha256(text.encode())
        for im in images:
            h.update(im.tobytes())
        yield [
            dict(**meta, protocol="grouped" if grouped else "single", request=h.hexdigest())
            for meta, _, _ in part
        ], text, images, keys


def validate(rows, complete=True):
    if not rows or len({(r["model"], r["version"], r["protocol"]) for r in rows}) != 1:
        raise ValueError("Missing or inconsistent run")
    grouped = rows[0]["protocol"] == "grouped"
    expected = [m for block, _, _, _ in packed(grouped) for m in block]
    if (
        len(rows) > len(expected)
        or (complete and len(rows) != len(expected))
        or (grouped and len(rows) % 28)
    ):
        raise ValueError("Wrong sample count")
    for row, meta in zip(rows, expected):
        if any(row[k] != v for k, v in meta.items()) or row["answer"] not in LEVELS:
            raise ValueError("Wrong request or response")


def run(dest, model, limit, grouped=False):
    exe = shutil.which("codex")
    if not exe:
        raise RuntimeError("Codex CLI required for live calls")
    version = subprocess.check_output([exe, "--version"], text=True).strip()
    rows = load(dest) if dest.exists() else []
    if rows:
        validate(rows, False)
        if (rows[0]["model"], rows[0]["version"], rows[0]["protocol"]) != (
            model,
            version,
            "grouped" if grouped else "single",
        ):
            raise ValueError("Use a new destination for a different model, protocol or CLI version")
    skip = len(rows) // (28 if grouped else 1)
    for block, text, images, keys in list(packed(grouped))[skip : skip + limit]:
        answers, notices = call(exe, model, text, images, keys)
        rows.extend(
            dict(**meta, model=model, version=version, notices=notices, answer=answer)
            for meta, answer in zip(block, answers, strict=True)
        )
        save(dest, rows)
        print(len(rows), block[0]["mode"], notices, flush=True)
    return rows


def score(rows):
    validate(rows)
    labels = design()
    out = []
    for mode in ("text", "chart"):
        p = {int(r["key"]): r["answer"] for r in rows if r["mode"] == mode}
        y = {r["key"]: r["target"] for r in labels}
        ok = {i: y[i] == p[i] for i in y}
        edges = [(r["parent"], r["key"]) for r in labels if r["parent"] != ""]

        def paired(change):
            return sum(ok[i] and ok[j] for i, j in edges if (y[i] != y[j]) == change)

        out.append(
            dict(
                model=rows[0]["model"],
                mode=mode,
                protocol=rows[0]["protocol"],
                n=len(y),
                correct=sum(ok.values()),
                **{"hit_" + w: sum(ok[i] and y[i] == w for i in y) for w in LEVELS},
                change_ok=paired(True),
                steady_ok=paired(False),
            )
        )
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument(
        "--live", action="store_true", help="Send benchmark prompts via signed-in Codex CLI"
    )
    p.add_argument("--grouped", action="store_true", help="One shared context per modality")
    p.add_argument("--limit", type=int, default=56)
    p.add_argument("--model", default=MODEL)
    p.add_argument("--dest", type=Path, default=OUT)
    args = p.parse_args()
    if not 1 <= args.limit <= 56:
        p.error("Expected 1..56 calls")
    path = args.dest / "gpt.csv"
    data = run(path, args.model, args.limit, args.grouped) if args.live else load(path)
    if not args.live or len(data) == 56:
        save(args.dest / "gpt_scores.csv", score(data))
