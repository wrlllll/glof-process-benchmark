"""Frozen local image + text pilot. Inference never reads outcome files."""

import argparse
import hashlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from r014_six import DESIGNS, OUT, TIMES, commands, write

REVISION = "d039ab0d4b9311b617e8ffec1d06c8464364aeb3"
SHA256 = "74dea5904032e5ae99a2e0eef5179e6ac0f1dedc3ab0c7c2a5d4d387c843203e"
FBS = (100, 180, 260)
TASKS = ("first", "pair", "forecast", "reverse", "blank")


def chart(d, i, blank=False):
    # Fixed axes, fonts and range across trials, no downstream information.
    image = Image.new("RGB", (512, 512), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=18)
    x = lambda t: round(58 + 66 * t)
    y = lambda v: round(328 - 2.95 * v)
    draw.text((58, 14), "Inlet displacement (mm)", font=font, fill="black")
    for v in (-40, -20, 0, 20, 40, 60, 80):
        draw.text((48, y(v)), str(v), font=font, fill="black", anchor="rm")
        draw.line((58, y(v), 500, y(v)), fill="#888888" if v == 0 else "#dddddd", width=2)
    for t in range(7):
        draw.line((x(t), 50, x(t), 448), fill="#dddddd")
        draw.text((x(t), 456), str(t), font=font, fill="black", anchor="mt")
    draw.text((260, 481), "Time (s)", font=font, fill="black", anchor="mt")
    if not blank:
        draw.line(
            [(x(t), y(v)) for t, v in zip(TIMES, commands(d)[i])],
            fill="#00568b",
            width=4,
            joint="curve",
        )
    return image


def question(task, f):
    if task == "first":
        text = "At 0.6 seconds, is the blue curve above 40 mm?"
    elif task == "pair":
        text = "Are any two peaks above 40 mm less than one second apart?"
    else:
        text = (
            f"Still depth is 300 mm. The dam starts 12 m from the inlet, with a 3:1 "
            f"horizontal to vertical slope and a 240 mm wide crest {f} mm above still water. "
            "This graph shows all inlet pulses up to 6.7 s. From 6.7 to 14 s, will the "
            "peak outward discharge at the far edge exceed 0.1 L/s per metre?"
        )
    return text + (" Answer No or Yes." if task == "reverse" else " Answer Yes or No.")


def geometry_prompt(d, f):
    _, _, slope, width, _ = DESIGNS[d]
    return (
        f"Still depth is 300 mm. The horizontal dam crest starts 12 m from the inlet. "
        f"The upstream slope is {slope:g}:1 (horizontal to vertical). "
        f"The crest is {round(width*1000)} mm wide and {f} mm above still water. "
        "This graph shows all inlet pulses up to 6.7 s. From 6.7 to 14 s, will the "
        "peak outward discharge at the far edge exceed 0.1 L/s per metre? Answer Yes or No."
    )


def requests(geometry):
    if geometry == "repeat":
        for d in (7, 20):
            yield "repeat", 180, d, geometry_prompt(d, 180)
    elif geometry:
        for d in (6, 16, 17, 18, 19):
            for f in FBS if d == 6 else [180]:
                yield "geometry", f, d, geometry_prompt(d, f)
    else:
        for task in TASKS:
            for f in FBS if task not in ("first", "pair") else [180]:
                for d in [6] if task == "blank" else [6, 7]:
                    yield task, f, d, question(task, f)


def run(folder, threads, geometry=False):
    import torch
    from transformers import AutoProcessor, Idefics3ForConditionalGeneration

    with (folder / "model.safetensors").open("rb") as fp:
        digest = hashlib.sha256()
        for chunk in iter(lambda: fp.read(1024 * 1024), b""):
            digest.update(chunk)
        if digest.hexdigest() != SHA256:
            raise ValueError("Unrecognized weights")
    torch.set_num_threads(threads)
    processor = AutoProcessor.from_pretrained(folder, local_files_only=True)
    processor.image_processor.do_image_splitting = False
    processor.image_processor.size = {"longest_edge": 512}
    model = Idefics3ForConditionalGeneration.from_pretrained(folder, local_files_only=True).eval()
    ids = [processor.tokenizer.encode(s, add_special_tokens=False) for s in (" Yes", " No")]
    if ids != [[9230], [2838]]:
        raise ValueError("Unexpected tokenizer")
    rows = []
    with torch.inference_mode():
        for task, f, d, text in requests(geometry):
            content = [dict(type="image"), dict(type="text", text=text)]
            prompt = processor.apply_chat_template(
                [dict(role="user", content=content)], add_generation_prompt=True
            )
            for i in range(1 if task == "blank" else 20):
                image = chart(d, i, task == "blank")
                data = processor(text=prompt, images=[image], return_tensors="pt")
                logits = model(**data, use_cache=False).logits[0, -1]
                gap = float(logits[9230] - logits[2838])
                if not np.isfinite(gap):
                    raise ArithmeticError("Invalid answer logits")
                rows.append(dict(task=task, F=f, d=d, i=i, yes_minus_no=round(gap, 6)))
            print(task, f, len(rows), flush=True)
    name = (
        "vlm_repeat.csv" if geometry == "repeat" else ("vlm_geometry.csv" if geometry else "vlm.csv")
    )
    write(OUT / name, rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--threads", type=int, default=4)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--geometry", action="store_true")
    group.add_argument("--repeat", action="store_true")
    args = parser.parse_args()
    run(args.folder, args.threads, "repeat" if args.repeat else args.geometry)
