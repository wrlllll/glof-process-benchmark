"""Experimental first-order velocity-increment filter. Not a validated Boussinesq solver.
Dispersive operator follows the linear-in-acceleration terms of Peregrine (1967).
Switch back to the unmodified wet/dry scheme before the shoreline.
"""
from functools import partial
import numpy as np
from scipy.linalg import solve_banded
from r014_beach import simulate, scores, FILES
from r014_order import dump


def bands(bed,dx,cut):
    d = np.maximum(-bed,0.)
    weight=np.clip((d-cut)/.2,0,1)
    weight[[0,-1]]=0.
    # I - D/2 * (D a)_xx + D^2/6 * a_xx applied to acceleration a.
    mat=np.zeros((3,len(d)))
    mat[1]=1+weight*2/3*(d/dx)**2
    mat[0,1:]=weight[:-1]*d[:-1]*(d[:-1]/6-d[1:]/2)/dx**2
    mat[2,:-1]=weight[1:]*d[1:]*(d[1:]/6-d[:-1]/2)/dx**2
    return mat


def make_filter(bed,dx,cut):
    mat=bands(bed,dx,cut)
    active=mat[1]>1
    def correct(h,q,u):
        if np.any(h[active]<1.e-5):
            raise ArithmeticError("dry cell inside dispersive region")
        delta=np.divide(q,h,out=np.zeros_like(q),where=h>1.e-10)-u
        adjusted=solve_banded((1,1),mat,delta,check_finite=False)
        q[active]=(u[active]+adjusted[active])*h[active]
    return correct


if __name__=='__main__':
    points,stats=[],[]
    for height in FILES:
        for dx,cfl in [(.1,.42),(.05,.42),(.025,.42),(.05,.25)]:
            for cut in [None,.2,.4]:
                tag="SWE" if cut is None else f"filter{cut}"
                factory=None if cut is None else partial(make_filter,cut=cut)
                rows=simulate(height,dx,'travelling',factory,cfl)
                for r in rows:
                    r.update(method=tag,cfl=cfl)
                points.extend(rows)
                for t in sorted(set(r['t'] for r in rows))+['all']:
                    sample=[r for r in rows if t=='all' or r['t']==t]
                    stats.append(dict(H=height,dx=dx,cfl=cfl,method=tag,t=t,**scores(sample)))
                print(height,dx,cfl,tag,round(stats[-1]['rmse_h_by_H'],4),flush=True)
    dump('dispersion_profiles.csv',points)
    dump('dispersion_scores.csv',stats)
