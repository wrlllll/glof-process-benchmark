"""Opt-in GPT subject evaluation. Default action only scores archived outputs."""

import argparse, csv, hashlib, json, shutil, subprocess, tempfile
from pathlib import Path
from r014_update import LEVELS, design
from r014_update_pilot import chart, observations, prompt

OUT = Path(__file__).resolve().parents[1] / "artifacts/benchmark/r014/models"
MODEL = "gpt-6.2-sol"
INSTRUCTIONS = (
    "You are a benchmark participant. Use only the supplied conditions and initial image attachments. "
    "Do not call tools, read files, or search. Return only the requested JSON with a single answer field."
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


def parse(events):
    messages = []
    completed = False
    for line in events.splitlines():
        event = json.loads(line)
        if event["type"] in ("turn.failed", "error"):
            raise ValueError("Unsuccessful turn")
        if event["type"] == "turn.completed":
            completed = True
        if "item" in event:
            item = event["item"]
            if item["type"] not in ("agent_message", "reasoning"):
                raise ValueError("Unexpected tool event")
            if event["type"] == "item.completed" and item["type"] == "agent_message":
                messages.append(item["text"])
    if not completed or len(messages) != 1:
        raise ValueError("Incomplete or ambiguous response")
    data = json.loads(messages[0])
    if not isinstance(data, dict) or set(data) != {"answer"} or data["answer"] not in LEVELS:
        raise ValueError("Invalid model response")
    return data["answer"]


def call(exe, model, text, image):
    schema = dict(
        type="object",
        properties=dict(answer=dict(type="string", enum=list(LEVELS))),
        required=["answer"],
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
        if image is not None:
            image.save(root / "input.png")
            args += ["--image", str(root / "input.png")]
        result = subprocess.run(
            args + ["-"],
            input=text,
            text=True,
            encoding="utf8",
            capture_output=True,
            timeout=180,
            cwd=root,
        )
        if result.returncode:
            raise RuntimeError("GPT CLI failed: " + (result.stderr[-400:] or result.stdout[-400:]))
        return parse(result.stdout)


def validate(rows, complete=True):
    if not rows or len({(r["model"], r["version"]) for r in rows}) != 1:
        raise ValueError("Missing or inconsistent run")
    expected = [m for m, _, _ in items()]
    if len(rows) > len(expected) or (complete and len(rows) != len(expected)):
        raise ValueError("Wrong sample count")
    for row, meta in zip(rows, expected):
        if any(row[k] != v for k, v in meta.items()) or row["answer"] not in LEVELS:
            raise ValueError("Wrong request or response")


def run(dest, model, limit):
    exe = shutil.which("codex")
    if not exe:
        raise RuntimeError("Codex CLI required for live calls")
    version = subprocess.check_output([exe, "--version"], text=True).strip()
    rows = load(dest) if dest.exists() else []
    if rows:
        validate(rows, False)
        if (rows[0]["model"], rows[0]["version"]) != (model, version):
            raise ValueError("Use a new destination for a different model or CLI version")
    pending = list(items())[len(rows) :]
    for meta, text, image in pending[:limit]:
        answer = call(exe, model, text, image)
        rows.append(dict(**meta, model=model, version=version, answer=answer))
        save(dest, rows)
        print(len(rows), meta["mode"], flush=True)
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
    p.add_argument("--limit", type=int, default=56)
    p.add_argument("--model", default=MODEL)
    p.add_argument("--dest", type=Path, default=OUT)
    args = p.parse_args()
    if not 1 <= args.limit <= 56:
        p.error("Expected 1..56 calls")
    path = args.dest / "gpt.csv"
    data = run(path, args.model, args.limit) if args.live else load(path)
    if not args.live or len(data) == 56:
        save(args.dest / "gpt_scores.csv", score(data))
