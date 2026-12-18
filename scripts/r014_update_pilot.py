"""Frozen CPU pilot with the same public reference library in every question."""

import argparse
import hashlib
from pathlib import Path
from itertools import product
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from r014_update import BANK, LEVELS, design, library, write
from r014_six_vlm import SHA256

TIMES = (1800, 3200, 3250, 3300, 3700)


def observations(row):
    if not row["times_ms"]:
        return []
    return list(
        zip(map(int, row["times_ms"].split("_")), map(int, row["values_centi_mm"].split("_")))
    )


def chart(obs, blank=False):
    im = Image.new("RGB", (512, 512), "white")
    d = ImageDraw.Draw(im)
    font = ImageFont.load_default(size=24)
    d.text((256, 26), "Extra inlet readings (mm)", fill="black", font=font, anchor="mt")
    for y in (0, 20, 40, 60, 80):
        d.line((74, 400 - y * 3, 488, 400 - y * 3), fill="#ccd6da", width=2)
        d.text((60, 400 - y * 3), str(y), fill="black", font=font, anchor="rm")
    if not obs:
        d.text((280, 260), "None", fill="black", font=font, anchor="mm")
    for x, (t, v) in zip([280] if len(obs) == 1 else [175, 375], obs):
        d.text((x, 441), f"{t/1000:.2f} s", fill="black", font=font, anchor="mt")
        if not blank:
            top = 400 - round(3 * v / 100)
            d.rectangle((x - 50, top, x + 50, 400), fill="#116484")
            d.text((x, top - 12), f"{v/100:.2f}", fill="black", font=font, anchor="mb")
    return im


def prompt(slope, obs, mode, reverse, rotation, task):
    observed = (
        "Extra inlet readings (mm): "
        + (", ".join(f"{t/1000:.2f} s = {v/100:.2f}" for t, v in obs) or "none")
        + "."
    )
    if mode != "text":
        observed = "Extra inlet readings are shown in the image."
    if task == "read":
        return (
            observed
            + f" Is the extra reading at {obs[-1][0]/1000:.2f} s above 60 mm? Answer Yes or No."
        )
    waves, labels = library()
    table = [
        " ".join(f"{waves[i,t]:.2f}" for t in TIMES) + " -> " + labels[slope, g]
        for i, g in enumerate(BANK)
    ]
    options = LEVELS[rotation:] + LEVELS[:rotation]
    return (
        f"Slope {slope}:1. Exactly one of these simulations generated the observations. "
        "All four have identical whole-second samples. Reference inlet heights (mm) at 1.80, 3.20, 3.25, 3.30, 3.70 s -> discharge above threshold:\n"
        + "\n".join(table[::-1] if reverse else table)
        + "\n"
        + observed
        + " Keep every row matching all extra readings. If all matching outcomes are Yes, answer Yes. "
        "If all are No, answer No. If both remain possible, answer Unknown. Answer with one word: "
        + ", ".join(options)
        + "."
    )


def requests():
    # Never put the case key, parent, support or target in the rendered input.
    for row in design():
        obs = observations(row)
        for mode in ("text", "chart", "masked"):
            variants = [(0, 0)] if mode == "masked" else product(range(2), range(3))
            for rev, rot in variants:
                yield row["key"], obs, mode, rev, rot, "decide", prompt(
                    row["slope"], obs, mode, rev, rot, "decide"
                )
            if obs and mode != "masked":
                yield row["key"], obs, mode, 0, 0, "read", prompt(
                    row["slope"], obs, mode, 0, 0, "read"
                )


def infer(folder, threads, generate=requests, output="pilot"):
    import torch
    from transformers import AutoProcessor, Idefics3ForConditionalGeneration

    with (folder / "model.safetensors").open("rb") as fp:
        if hashlib.file_digest(fp, "sha256").hexdigest() != SHA256:
            raise ValueError("Unrecognized weights")
    torch.set_num_threads(threads)
    processor = AutoProcessor.from_pretrained(folder, local_files_only=True)
    processor.image_processor.do_image_splitting = False
    processor.image_processor.size = {"longest_edge": 512}
    tok = processor.tokenizer
    model = Idefics3ForConditionalGeneration.from_pretrained(folder, local_files_only=True).eval()
    ids = [9230, 2838, 34695]
    if [tok.encode(" " + s, add_special_tokens=False) for s in LEVELS] != [[i] for i in ids]:
        raise ValueError("Tokenizer mismatch")
    rows = []
    cache = {}
    with torch.inference_mode():
        for key, obs, mode, rev, rot, task, text in generate():
            im = None if mode == "text" else chart(obs, mode == "masked")
            fingerprint = hashlib.sha256(text.encode() + (im.tobytes() if im else b"")).hexdigest()
            if fingerprint not in cache:
                if im is None:
                    data = tok(
                        "<|im_start|>User: " + text + "<end_of_utterance>\nAssistant:",
                        add_special_tokens=False,
                        return_tensors="pt",
                    )
                else:
                    content = [dict(type="image"), dict(type="text", text=text)]
                    s = processor.apply_chat_template(
                        [dict(role="user", content=content)], add_generation_prompt=True
                    )
                    data = processor(text=s, images=[im], return_tensors="pt")
                logits = model(**data, use_cache=False).logits[0, -1, ids].tolist()
                if not np.isfinite(logits).all():
                    raise ValueError("Invalid logits")
                cache[fingerprint] = [round(x, 6) for x in logits]
            rows.append(
                dict(
                    key=key,
                    mode=mode,
                    rev=rev,
                    rot=rot,
                    task=task,
                    sha256=fingerprint,
                    **dict(zip(LEVELS, cache[fingerprint])),
                )
            )
            if len(rows) % 40 == 0:
                print(len(rows), len(cache), flush=True)
    write(output, rows)
    print(len(rows), len(cache))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--threads", type=int, default=4)
    args = p.parse_args()
    infer(args.folder, args.threads)
