"""Out-of-sample profile diagnostic, no calibration. NOAA canonical beach.
Input files from https://nctr.pmel.noaa.gov/benchmark/Laboratory/Laboratory_CanonicalBathymetry/
No wave overtopping occurs in this geometry. Reference points are not independent events.
"""
import hashlib
import re
import numpy as np
from r014_channel import evolve, G, OUT, write

DATA = OUT.parents[2]/'data/r014/noaa'
FILES = {
    .0185: ('0.0185', 'e55d5c08e8882b28147436b6b4c5c50b79f73ba0fce42242c5a6f47a59314845'),
    .3: ('0.03', '52009f2af705b5c3a43bcd7149999042b7d1efc0db29913fffbb1d77dbc662f9'),
}


def profiles(height):
    import xlrd
    key, sha = FILES[height]
    path = DATA / f'CanonicalBathymetry_H_{key}.xls'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=sha:
        raise ValueError('Unexpected observation file')
    sheet = xlrd.open_workbook(str(path)).sheet_by_index(0)
    if height == .3 and sheet.name != 'data0.3.txt':
        raise ValueError('Confirm wave height from NOAA website and tab')
    for j in range(0,sheet.ncols,2):
        labels = [int(re.search(r't=(\d+)',sheet.cell_value(0,k))[1]) for k in (j,j+1)]
        assert labels[0]==labels[1]
        pairs = [sheet.row_values(i,j,j+2) for i in range(1,sheet.nrows)]
        yield labels[0], np.array([pair for pair in pairs if pair!=['','']], dtype=float).T


def simulate(height, dx, velocity, factory=None, cfl=.42):
    # NOAA x is positive offshore. Integrator coordinate points toward land.
    x = (np.arange(round(134/dx))+.5)*dx-120
    bed = np.maximum(x/19.85,-1)
    gamma = np.sqrt(3*height/4)
    xs = 19.85 + np.arccosh(np.sqrt(20))/gamma
    eta = height/np.cosh(gamma*(x+xs))**2
    h = np.maximum(eta-bed,0)
    u = np.sqrt(G*(1+height))*eta/(1+eta) if velocity=='travelling' else 2*np.sqrt(G)*(np.sqrt(1+eta)-1)
    q = h*u
    correction = factory(bed,dx) if factory else None
    details = []
    last = 0
    for time, (xp, obs) in profiles(height):
        h,q,_,_ = evolve(h,q,bed,dx,(time-last)/np.sqrt(G),cfl,len(h)//2,0,correction=correction)
        last = time
        # Compare nonnegative total depths on the same bed at every point.
        # Keep separately any observed amplitude below the local bed.
        zp = np.maximum(-xp/19.85,-1)
        pred_h = np.interp(-xp,x,h)
        for pos,z,value,model_h in zip(xp,zp,obs,pred_h):
            details.append(dict(H=height,dx=dx,velocity=velocity,t=time,x=pos,
                                obs_eta=value,bed=z,obs_h=max(value-z,0),pred_h=model_h,
                                below_bed=int(value<z),dry_model=int(model_h<1e-5)))
    return details


def scores(rows):
    arr = np.array([[row[k] for k in ['obs_h','pred_h','below_bed','dry_model','obs_eta','bed']] for row in rows])
    obs, pred, below, dry, amp, bed = arr.T
    e = pred-obs
    wet = (obs>1e-5)&(dry==0)
    peak = np.where(dry==0,pred+bed,-np.inf)
    by_time = rows[0]['t']==rows[-1]['t']
    return dict(obs_peak=max(amp) if by_time else None,
                obs_peak_x=rows[np.argmax(amp)]['x'] if by_time else None,
                pred_peak=max(peak) if by_time else None,
                pred_peak_x=rows[np.argmax(peak)]['x'] if by_time else None,
                n=len(e), below_bed=int(sum(below)), model_dry=int(sum(dry)),
                wet_both=int(sum(wet)), rmse_h=np.sqrt(np.mean(e**2)),
                rmse_h_by_H=np.sqrt(np.mean(e**2))/rows[0]['H'],
                bias_h=np.mean(e), rmse_eta_both_wet=np.sqrt(np.mean((pred[wet]+bed[wet]-amp[wet])**2)))


if __name__=='__main__':
    OUT.mkdir(exist_ok=True,parents=True)
    points, summary = [], []
    for height in FILES:
        for dx,v in [(.2,'travelling'),(.1,'travelling'),(.05,'travelling'),(.025,'travelling'),(.05,'simple')]:
            rows = simulate(height,dx,v)
            points.extend(rows)
            for t in sorted({r['t'] for r in rows})+['all']:
                subset = [r for r in rows if t=='all' or r['t']==t]
                summary.append(dict(H=height,dx=dx,velocity=v,t=t,**scores(subset)))
            print(summary[-1],flush=True)
    write('beach_profiles.csv',points)
    write('beach_metrics.csv',summary)
