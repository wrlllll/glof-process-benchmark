"""Independent HR Wallingford signal audit, not signed flux or verified non-events.
Silva, Sutherland & Harpham (2018), CC BY 4.0, doi:10.5281/zenodo.1320821.
Only derived summaries are written. The original files remain outside Git.
"""
import argparse
import hashlib
import io
import re
import zipfile
from pathlib import Path

import numpy as np
from r014_history import write

OUT = Path(__file__).resolve().parents[1]/'artifacts/benchmark/r014/margin'
FILES = {
    'PostProcessedResults.zip':'37ba4c7f62c3c094ccc96c9ed4a257ee9bb654e44790c7cc8cf671cc5fd0cb8a',
    'PostProcessedResultsDefinition.xlsx':'1d42ec1e095313886ebba83c8569298073337e03637503350a984987404207fb',
}


def load(z, path):
    raw=z.read(path)
    header=raw.split(b'\n',2)
    if header[1].split(b',')[:3]!=[b'Model Time (s)',b'Processed Data',b'Calibrated Data']:
        raise ValueError('Unexpected data columns')
    t,level=np.loadtxt(io.BytesIO(raw),skiprows=2,delimiter=',',usecols=(0,2),unpack=True)
    if not (np.isfinite(t).all() and np.isfinite(level).all() and t[0]==0 and np.all(np.diff(t)>0)):
        raise ValueError(path)
    return t,level,header[0].strip().decode().split(',')[-1]


def classify(ok, tank_abs_mm, rise_mm, crest_max, factor):
    # Deliberately separated exploratory bands, not instrument detection limits.
    if not ok:
        return 'excluded'
    if tank_abs_mm <= .5*factor and crest_max <= .01*factor:
        return 'quiet'
    if rise_mm >= 5*factor and crest_max >= .1*factor:
        return 'active'
    return 'unclear'


def audit(folder):
    import openpyxl
    for key,digest in FILES.items():
        if hashlib.sha256((folder/key).read_bytes()).hexdigest()!=digest:
            raise ValueError('Source checksum: '+key)
    wb=openpyxl.load_workbook(folder/'PostProcessedResultsDefinition.xlsx',data_only=True,read_only=True)
    names={r[11]:r[26] for r in list(wb.worksheets[0].values)[3:] if r[11]}
    tm={int(r[1]):float(r[4]) for r in list(wb.worksheets[1].values)[7:31]}
    wb.close()
    rows=[]
    with zipfile.ZipFile(folder/'PostProcessedResults.zip') as z:
        pairs={}
        for name in z.namelist():
            stem,ch=Path(name).stem.rsplit('_Ch',1)
            if ch not in ('7','8') or ch in pairs.setdefault(stem,{}):
                raise ValueError(name)
            pairs[stem][ch]=name
        for stem,files in sorted(pairs.items()):
            reasons=[]
            if stem not in names:
                reasons.append('metadata')
            condition,waves=map(int,re.search(r'WC(\d+)No(\d+)',stem).groups())
            t,x,u=load(z,files['7'])
            hz=round((len(t)-1)/t[-1])
            if max(abs(np.diff(t)-1/hz))>1.1e-6:
                reasons.append('irregular')
            if u!='m':
                reasons.append('tank_unit')
            ratio=(t[-1]+1/hz)/(waves*tm[condition])
            if not .8<=ratio<=1.5:
                reasons.append('duration')
            before=np.median(x[t<10])
            change=1000*(np.median(x[t>=t[-1]-10])-before)
            absolute=1000*max(abs(x-before))
            if '8' not in files:
                reasons.append('missing_crest')
                crest=None
            else:
                tc,y,unit=load(z,files['8'])
                if not np.array_equal(t,tc):
                    reasons.append('clock')
                if unit:
                    raise ValueError('Review crest calibration')
                start=np.median(y[tc<10])
                if abs(start)>.5:
                    reasons.append('crest_offset')
                crest=max(y-start)
            entry=dict(run=stem,seed=names.get(stem,''),hz=hz,duration_s=round(len(t)/hz,5),
                       duration_ratio=round(ratio,6),paired=int('8' in files),
                       reason='+'.join(reasons) or 'eligible',tank_abs_mm=round(absolute,6),
                       rise_mm=round(change,6),crest_delta=round(crest,7) if crest is not None else '')
            for name,k in [('half',.5),('base',1.),('double',2.)]:
                entry[name]=classify(not reasons,absolute,change,crest,k)
            rows.append(entry)
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path,help='Directory with the unmodified ZIP and definition workbook')
    data=audit(p.parse_args().folder)
    OUT.mkdir(exist_ok=True,parents=True)
    write(OUT/'hrw.csv',data)
    from collections import Counter
    for col in ('reason','half','base','double'):
        print(col, Counter(r[col] for r in data))
