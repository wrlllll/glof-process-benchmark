"""Post-hoc chart reader for the fixed public rendering, without simulation state."""

import numpy as np
from PIL import Image

from r014_six import OUT, write
from r014_six_vlm import chart


def read_peaks(image):
    # Fixed chart calibration. Identify contiguous blue strokes above the 40 mm line.
    a = np.array(image.convert("RGB"), dtype=int)
    blue = a[:, :, 2] - a[:, :, 0] > 30
    rows = (np.arange(image.height) + 0.5) * 512 / image.height < 210
    columns = np.flatnonzero(blue[rows].any(axis=0))
    if not len(columns):
        return np.array([])
    clusters = np.split(columns, np.flatnonzero(np.diff(columns) > 1) + 1)
    return np.array([((chunk.mean() + 0.5) * 512 / image.width - 58) / 66 for chunk in clusters])


def read_chart(image):
    times = read_peaks(image)
    return int(any(abs(times - 0.6) < 0.15)), int(any(np.diff(times) < 1.0))


def analyse(labels):
    targets = {(r["d"], r["i"]): r for r in labels if r["stage"] in ("pairs", "transfer")}
    results = []
    for d in (6, 7, 12, 13, 14, 15):
        images = [chart(d, i) for i in range(20)]
        for size in (512, 128, 64, 32):
            nfirst = npair = accepted = hits = fine = 0
            for i, image in enumerate(images):
                if size < 512:
                    image = image.resize((size, size), Image.Resampling.LANCZOS)
                first, pair = read_chart(image)
                row = targets[d, i]
                nfirst += first == int(row["bits"][0])
                npair += pair == row["pair"]
                fine += pair == int(row["pattern"][2])
                if row["strict"]:
                    accepted += 1
                    hits += pair == row["label"]
            results.append(
                dict(
                    d=d,
                    F=180,
                    size=size,
                    n=20,
                    first=nfirst,
                    pair=npair,
                    fine=fine,
                    eligible=accepted,
                    correct=hits,
                )
            )
    return results


if __name__ == "__main__":
    from r014_six_audit import collect

    write(OUT / "pixels.csv", analyse(collect()[1]))
