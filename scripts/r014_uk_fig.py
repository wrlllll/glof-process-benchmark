"""Read only measured grey paths, not the black numerical curves, from Fig. 17."""
import hashlib,sys
from pathlib import Path
import numpy as np
import pymupdf
from r014_transfer import OUT,save

SOURCE='https://www.pure.ed.ac.uk/ws/portalfiles/portal/17962916/article_26_07_2011.pdf'
SITES=[8.33,10.33,12.33,14.83,16.92]


def extract(path):
    with pymupdf.open(path) as pdf:
        paths=pdf[23].get_drawings()
    # Lower left tick, upper tick and horizontal span from the axes on manuscript p.23.
    for i,x in enumerate(SITES):
        group=paths[i*74:(i+1)*74]
        axis=group[3]['rect']
        y0=group[21]['rect'].y0
        high=group[25]['rect'].y0
        assert abs(axis.width-354)<.01 and abs(y0-high-33.25)<.01
        series={}
        for a in group:
            if a['width']!=2 or not .79<a['color'][0]<.81: continue
            for kind,p,q in a['items']:
                assert kind=='l'
                for pt in (p,q):
                    series.setdefault(pt.x,set()).add(pt.y)
        assert min(series)<133 and max(series)>486
        for u,y in sorted(series.items()):
            yield dict(x_m=x,t_s=round((u-axis.x0)*40/axis.width,5),
                       mm=round((y0-np.mean(sorted(y)))*(60 if i==4 else 100)/(y0-high),4),
                       vertices=len(y))


if __name__=='__main__':
    path=Path(sys.argv[1])
    print(hashlib.sha256(path.read_bytes()).hexdigest())
    save('uk_fig17.csv',extract(path))
