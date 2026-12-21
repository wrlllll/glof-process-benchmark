"""Second local text model. Same user messages as round ten, native chat wrapper."""

from pathlib import Path
import argparse, hashlib
import numpy as np
from r014_stations import save, read
from r014_update import LEVELS as WORDS, design
from r014_update_pilot import requests
from r014_update_joint import requests as joint, design as joint_design

REVISION = "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
DIGESTS = {
    "model.safetensors": "dd924a11b4c220f385b51ffa522daea7c9f3d850e31b162bb5661df483c6d3ee",
    "config.json": "98d2ff8cc47488d08a2b0b3acf4eb99ef210779b42bd48605f6b8e36acdbf670",
    "tokenizer_config.json": "5b5d4f65d0acd3b2d56a35b56d374a36cbc1c8fa5cf3b3febbbfabf22f359583",
    "tokenizer.json": "c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539",
}


def prompts():
    for panel, fn in [("base", requests), ("joint", joint)]:
        for key, _, mode, rev, rot, task, text in fn():
            if mode == "text":
                yield dict(
                    panel=panel,
                    key=key,
                    rev=rev,
                    rot=rot,
                    task=task,
                    sha256=hashlib.sha256(text.encode()).hexdigest(),
                ), text


def infer(folder, batch, threads):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    for f, sha in DIGESTS.items():
        with (folder / f).open("rb") as fp:
            if hashlib.file_digest(fp, "sha256").hexdigest() != sha:
                raise ValueError(f)
    torch.set_num_threads(threads)
    tok = AutoTokenizer.from_pretrained(folder, local_files_only=True, padding_side="left")
    model = AutoModelForCausalLM.from_pretrained(
        folder, local_files_only=True, torch_dtype=torch.float32, use_safetensors=True
    ).eval()
    ids = [tok.encode(w, add_special_tokens=False) for w in WORDS]
    print(ids, flush=True)
    if any(len(v) != 1 for v in ids):
        raise ValueError("Candidate is not a single token")
    rows = []
    data = list(prompts())
    with torch.inference_mode():
        for k in range(0, len(data), batch):
            part = data[k : k + batch]
            chats = [
                tok.apply_chat_template(
                    [dict(role="user", content=t)], tokenize=False, add_generation_prompt=True
                )
                for _, t in part
            ]
            inputs = tok(chats, padding=True, add_special_tokens=False, return_tensors="pt")
            logits = model(**inputs, use_cache=False, logits_to_keep=1).logits[
                :, -1, [v[0] for v in ids]
            ]
            for (meta, _), values in zip(part, logits.tolist()):
                rows.append(dict(**meta, **dict(zip(WORDS, [round(v, 6) for v in values]))))
            if k % 24 == 0:
                print(len(rows), flush=True)
    save("qwen", rows)


def audit():
    out = []
    predictions = []
    for model, rows in [
        ("Qwen", read("qwen")),
        (
            "Smol",
            [
                dict(panel=p, **r)
                for p, f in [("base", "pilot"), ("joint", "joint_logits")]
                for r in read("../update/" + f)
                if r["mode"] == "text"
            ],
        ),
    ]:
        runs = {}
        for (meta, _), r in zip(prompts(), rows, strict=True):
            if any(r[k] != str(v) for k, v in meta.items()):
                raise ValueError("Input mismatch")
            opts = WORDS[:2] if r["task"] == "read" else WORDS
            scores = [float(r[w]) for w in opts]
            if not np.isfinite(scores).all() or scores.count(max(scores)) != 1:
                raise ValueError("Invalid scores")
            pred = opts[np.argmax(scores)]
            runs.setdefault((r["panel"], r["task"], int(r["rev"]), int(r["rot"])), {})[
                int(r["key"])
            ] = pred
            predictions.append(dict(model=model, **meta, answer=pred))
        for (panel, task, rev, rot), ans in runs.items():
            base = design() if panel == "base" else joint_design()
            if task == "read":
                y = {
                    a["key"]: "Yes" if int(a["values_centi_mm"].split("_")[-1]) > 6000 else "No"
                    for a in base
                    if a["times_ms"]
                }
            else:
                y = {a["key"]: a["target"] for a in base}
            if set(ans) != set(y):
                raise ValueError("Wrong keys")
            changes = [
                (r["parent"], r["key"])
                for r in base
                if panel == "base"
                and task == "decide"
                and r["parent"] != ""
                and y[r["key"]] != y[r["parent"]]
            ]
            out.append(
                dict(
                    model=model,
                    panel=panel,
                    task=task,
                    rev=rev,
                    rot=rot,
                    n=len(y),
                    correct=sum(ans[i] == y[i] for i in y),
                    **{"hit_" + w: sum(ans[i] == y[i] == w for i in y) for w in WORDS},
                    **{"pred_" + w: sum(ans[i] == w for i in y) for w in WORDS},
                    change_ok=(
                        sum(ans[i] == y[i] and ans[j] == y[j] for i, j in changes) if changes else ""
                    ),
                    trio_ok=sum(ans[i] == y[i] for i in (5, 7, 8)) if panel == "joint" else "",
                )
            )
    return out, predictions


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--folder", type=Path)
    p.add_argument("--batch", type=int, default=6)
    p.add_argument("--threads", type=int, default=8)
    a = p.parse_args()
    if a.folder:
        infer(a.folder, a.batch, a.threads)
    for name, rows in zip(("models", "answers"), audit()):
        save(name, rows)
