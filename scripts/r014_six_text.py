"""Paired text-only diagnostic on the existing frozen model. No outcomes during inference."""

from argparse import ArgumentParser
from pathlib import Path
import hashlib

from r014_six import OUT, heights, write
from r014_six_vlm import SHA256, geometry_prompt, question


def describe(d, i, mode):
    times = [0.6, 1.0, 2.8, 3.2, 5.0, 5.4]
    x = heights(d, i)
    if mode == "values":
        return (
            "Inlet pulses (time in s, amplitude in mm): "
            + ", ".join(f"({t:.1f}, {a:g})" for t, a in zip(times, x))
            + ". Each pulse has a 0.4 s raised cosine shape. "
        )
    if mode == "peaks":
        t_high = [t for t, a in zip(times, x) if a > 40.0]
        return (
            "The three peaks above 40 mm are at "
            + ", ".join(f"{t:.1f}" for t in t_high)
            + " seconds. Each is 80 mm high, with a 0.4 s raised cosine shape. "
            "The remaining pulses are at "
            + ", ".join(f"{t:.1f}" for t, a in zip(times, x) if a <= 40.0)
            + f" seconds with amplitude {min(x):g} mm and the same shape. "
        )
    raise ValueError(mode)


def prompts():
    for d in (6, 7):
        for i in range(20):
            for mode in ("values", "peaks"):
                prefix = describe(d, i, mode)
                for task in ("first", "pair", "before", "after"):
                    if task in ("first", "pair"):
                        content = question(task, 180).replace(
                            "the blue curve", "the inlet displacement"
                        )
                    else:
                        content = geometry_prompt(d if task == "before" else d + 13, 180).replace(
                            "This graph shows", "These data describe"
                        )
                    for order in ("YN", "NY"):
                        s = content if order == "YN" else content.replace("Yes or No", "No or Yes")
                        yield d, i, mode, task, order, prefix + s


def infer(folder, threads):
    import torch
    from transformers import AutoProcessor, Idefics3ForConditionalGeneration

    with (folder / "model.safetensors").open("rb") as fp:
        digest = hashlib.sha256()
        for chunk in iter(lambda: fp.read(1024 * 1024), b""):
            digest.update(chunk)
        if digest.hexdigest() != SHA256:
            raise ValueError("Unrecognized weights")
    torch.set_num_threads(threads)
    tok = AutoProcessor.from_pretrained(folder, local_files_only=True).tokenizer
    model = Idefics3ForConditionalGeneration.from_pretrained(folder, local_files_only=True).eval()
    if [tok.encode(w, add_special_tokens=False) for w in (" Yes", " No")] != [[9230], [2838]]:
        raise ValueError("Invalid tokenizer")
    samples = list(prompts())
    tok.padding_side = "left"
    rows = []
    with torch.inference_mode():
        for start in range(0, len(samples), 8):
            pack = samples[start : start + 8]
            data = tok(
                ["<|im_start|>User: " + s + "<end_of_utterance>\nAssistant:" for *_, s in pack],
                add_special_tokens=False,
                padding=True,
                return_tensors="pt",
            )
            logits = model(**data, use_cache=False).logits[:, -1, :]
            for (d, i, mode, task, order, _), gap in zip(
                pack, (logits[:, 9230] - logits[:, 2838]).tolist()
            ):
                rows.append(
                    dict(d=d, i=i, mode=mode, task=task, order=order, yes_minus_no=round(gap, 6))
                )
            if len(rows) % 160 == 0:
                print(len(rows), flush=True)
    write(OUT / "text.csv", rows)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    infer(args.folder, args.threads)
