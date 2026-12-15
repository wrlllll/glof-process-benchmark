"""Extract plotted ink, never sensor data. PyMuPDF and NumPy required.
Inputs Tessema et al. 2019, JMSE 7, 221, doi:10.3390/jmse7070221 (CC BY 4.0).
No smoothing, no filling dash gaps, no reconstruction of hidden curves.
"""
import argparse
import csv
import hashlib
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parents[1] / "artifacts/benchmark/r014"
SHA = "564fffda255f656c81bfabf8f06acf332b2268f191d90346685026fabf11b6a4"
CASE = "185_2.25s_4.5_2H_200"
# xref, left/right (0..12 s), top/bottom (-5..35 mm; -150..150 mm for waves).
CREST = {11:(611,174,741,79,338), 12:(611,1003,1579,77,332),
         13:(612,169,761,92,332), 15:(612,995,1593,92,344), 16:(613,173,741,87,338)}
WAVE = [(514,275,1558,77,345), (515,268,1562,48,315), (516,272,1562,27,306)]
# Hand-picked guide points in native pixel space on isolated leading lobes.
# Only pixels on visible ink near the guide are read. Curves merge elsewhere.
GUIDES = {
    1: [(459,171),(464,137),(468,119),(475,108),(480,126),(486,145),(493,181)],
    2: [(387,174),(402,162),(418,137),(433,116),(444,149),(449,170)],
    3: [(365,161),(382,154),(393,149),(401,141),(404,125),(408,152)],
    4: [(510,184),(524,174),(535,172),(544,175),(554,184),(566,197)],
    5: [(465,174),(480,168),(496,163),(510,163),(520,166)],
    6: [(465,158),(472,158),(490,153),(506,152),(520,156)],
    7: [(576,198),(598,188),(610,185),(621,186),(644,195)],
    8: [(574,166),(586,165),(599,166)],
    9: [(582,151),(594,151),(606,151)]
}


def read_images(pdf):
    import pymupdf
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != SHA:
        raise ValueError("PDF differs: recalibrate the axes and verify page images before use")
    with pymupdf.open(pdf) as doc:
        if not all(CASE in doc[p].get_text() for p in (8,9)):
            raise ValueError("Unmatched test labels")
        return {n: gray(doc,n) for n in [514,515,516,611,612,613]}


def gray(doc,n):
    import pymupdf
    pix = pymupdf.Pixmap(doc,n)
    return np.frombuffer(pix.samples, np.uint8).reshape(pix.height,pix.width,pix.n)[:,:,0]


def trace_channel(img, ch, darkness=120):
    is_wave = ch < 10
    if is_wave:
        ref, l, r, top, bottom = WAVE[(ch-1)%3]
        xx, yy = zip(*GUIDES[ch])
        cols = range(xx[0],xx[-1]+1)
    else:
        ref, l, r, top, bottom = CREST[ch]
        cols = range(l,r+1)
    rows = []
    for x in cols:
        pixels = np.flatnonzero(img[ref][top:bottom+1,x] < darkness) + top
        if is_wave:
            guide = np.interp(x,xx,yy)
            pixels = pixels[abs(pixels-guide) <= (7 if ch <= 3 else 4)]
        if not len(pixels):
            continue
        scale = (300 if is_wave else 40) / (bottom-top)
        mm = (150 if is_wave else 35) - (pixels-top)*scale
        rows.append(dict(ch=ch, xref=ref, x_px=x, time_s=round(12*(x-l)/(r-l),5),
                         centre_mm=round(float(np.median(mm)),3), ink_low_mm=round(mm.min(),3),
                         ink_high_mm=round(mm.max(),3), separated_ink=int(np.any(np.diff(pixels)>1))))
    return rows


def sustained(rows, level, field='centre_mm', count=3):
    for i in range(len(rows)-count+1):
        group=rows[i:i+count]
        if group[-1]['x_px']-group[0]['x_px']==count-1 and min(r[field] for r in group)>=level:
            return group[0]['time_s']
    return None


def save(path, rows):
    with path.open('w',encoding='utf8',newline='') as fp:
        w = csv.DictWriter(fp,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def extract(pdf, out=OUT):
    images = read_images(pdf)
    out.mkdir(parents=True,exist_ok=True)
    stats = []
    for name, channels in [('wave_lobes', GUIDES), ('crest_depth', CREST)]:
        all_rows = []
        for ch in channels:
            rows = trace_channel(images,ch)
            all_rows.extend(rows)
            peak = max(rows, key=lambda r:r['centre_mm'])
            d = dict(ch=ch, columns=len(rows), start_s=rows[0]['time_s'], end_s=rows[-1]['time_s'],
                     peak_s=peak['time_s'], peak_mm=peak['centre_mm'],
                     upper_ink_mm=max(r['ink_high_mm'] for r in rows),
                     ambiguous_columns=sum(r['separated_ink'] for r in rows))
            if ch in CREST:
                d.update({f'first_{t}mm_s':sustained(rows,t) for t in (1,2,3)})
                trial = [sustained(trace_channel(images,ch,cut),2,field)
                         for cut in (80,120,155) for field in ('ink_low_mm','centre_mm','ink_high_mm')]
                d.update(earliest_2mm_s=min(trial), latest_2mm_s=max(trial))
            stats.append(d)
        save(out/(name+'.csv'),all_rows)
    save(out/'wave_summary.csv',stats[:9])
    save(out/'crest_summary.csv',stats[9:])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('pdf',type=Path)
    extract(parser.parse_args().pdf)
