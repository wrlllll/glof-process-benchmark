"""Paired pilot. Hold out the evaluated pulse pair AND purge shared individual pulses."""
import csv
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from r014_order import OUT, dump, level, WAVES


def series(wave,sep,order):
    a,wa,b,wb=wave
    if order: a,wa,b,wb=b,wb,a,wa
    samples=[level((i-9)/10,a,wa)+level((i-9-round(10*sep))/10,b,wb) for i in range(37)]
    return np.round(np.array(samples)*1000,3)


def members(w):
    return {w[:2],w[2:]}


def evaluate():
    with (OUT/'sweep.csv').open() as fp:
        data=list(csv.DictReader(fp))
    ids=[]; stat=[]; seq=[]; peak=[]; examples=[]
    for j,row in enumerate(data):
        wave=tuple(float(row[k]) for k in ('a','wa','b','wb'))
        ids.append(WAVES.index(wave))
        hist=series(wave,float(row['sep']),int(row['order']))
        seq.append(hist)
        stat.append([float(row['fb_mm']),round(float(row['net_input'])*1000,5)])
        peak.append(float(row['peak_Lsm']))
        examples.append(dict(row_id=j,group=ids[-1],freeboard=stat[-1][0],input_Lm=stat[-1][1],
                             **{f'mm_{i:02d}':v for i,v in enumerate(hist)}))
    dump('inputs.csv',examples)
    seq=np.array(seq)
    ids=np.array(ids)
    stat=np.array(stat)
    peak=np.array(peak)
    assert np.array_equal(np.sort(seq[::2]),np.sort(seq[1::2]))
    assert np.array_equal(stat[::2],stat[1::2])
    maximum=seq.max(axis=1)
    peak_at=seq.argmax(axis=1)
    features=dict(static=stat,last=np.c_[stat,seq[:,-1]],maximum=np.c_[stat,maximum],
                  unordered=np.c_[stat,np.sort(seq)],
                  peak_time=np.c_[stat,maximum,peak_at],
                  sorted_time=np.c_[stat,np.sort(seq),peak_at],
                  ordered=np.c_[stat,seq])
    summary=[]; out=[]; folds=[]
    for th in [.01,.1,1.]:
        y=(peak>th).astype(int)
        mixed=y[::2]!=y[1::2]
        for variant,X in features.items():
            probs=np.full(len(y),np.nan)
            for g,wave in enumerate(WAVES):
                test=ids==g
                allowed=[i for i,w in enumerate(WAVES) if members(w).isdisjoint(members(wave))]
                train=np.isin(ids,allowed)
                assert not np.any(train&test)
                clf=RandomForestClassifier(n_estimators=100,random_state=61,min_samples_leaf=3,
                                           max_features=1.,n_jobs=1)
                clf.fit(X[train],y[train])
                probs[test]=clf.predict_proba(X[test])[:,1]
                folds.append(dict(threshold=th,model=variant,group=g,n_train=sum(train),
                                  n_test=sum(test),brier=np.mean((probs[test]-y[test])**2)))
            assert np.isfinite(probs).all()
            pred=probs>=.5
            both=(pred==y).reshape(-1,2).all(axis=1)
            rank=((probs[::2]-probs[1::2])*(y[::2]-y[1::2]))[mixed]
            r=dict(threshold=th,model=variant,n=len(y),positives=sum(y),brier=np.mean((probs-y)**2),
                   correct=sum(pred==y),pairs=sum(both),mixed=sum(mixed),both_mixed=sum(both[mixed]),
                   both_same=sum(both[~mixed]),rank_correct=sum(rank>0),tied=sum(rank==0))
            summary.append(r)
            if th==.1:print(r,flush=True)
            out.extend(dict(threshold=th,model=variant,row_id=j,group=g,y=t,prob=p)
                       for j,(t,p,g) in enumerate(zip(y,probs,ids)))
    dump('predictions.csv',out)
    dump('scores.csv',summary)
    dump('folds.csv',folds)


if __name__=='__main__':
    evaluate()
