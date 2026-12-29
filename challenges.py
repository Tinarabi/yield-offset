"""Generate the hardening counterexample and perturbations with fixed parameters."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from offset import fit, screen, study, branch
from report import render


def curve(knee=.001, hardening=3000, toe=0., noise=0., stride=1, reverse=False):
    """0-based samples. A deterministic ripple avoids random seed selection."""
    samples = []
    for i in range(201):
        e = i*(.01/200)
        if e < knee and i % stride:
            continue
        s = 2e5*e + math.sin(2e4*e) if e<knee else 2e5*knee+hardening*(e-knee)
        s += noise*math.cos(1.71*i) - toe*(1-math.exp(-e/.0002))
        if reverse and i==12:
            e=.0004
        samples.append((len(samples),e,s))
    return samples


CASES = {
    'hardening': {},
    'shallow': dict(knee=.0008,hardening=1000,noise=.8),
    'steep': dict(knee=.0022,hardening=45000,noise=.6),
    'toe': dict(knee=.002,hardening=15000,toe=18.,noise=.5),
    'sparse': dict(stride=9),
    'reversal': dict(reverse=True),
}
BOUNDS = dict(low=(0,.0012),high=(.0015,.0025))


def summarize(r):
    def decision(i):
        if i is None:
            return None
        c = r['cells'][i]
        return dict(index=i,**{k:c.get(k) for k in ('lo','hi','E_MPa','fit_rows',
            'crossing_status','rows','yield_MPa','reasons')})
    return dict(status=r['status'],warnings=r['warnings'],stiffness=r['stiffness'],
                valid_count=r['valid_count'],eligible_count=r['eligible_count'],
                score_only=decision(r['score_only']),proposal=decision(r['proposal']),
                auto=decision(r['auto']))


def main():
    folder = Path('hardening')
    flow = []
    for name,args in CASES.items():
        p = curve(**args)
        for ratio in (.6,.7,.8):
            r=study(p,**BOUNDS,ratio=ratio,first=False)
            item = dict(case=name,parameters=args,**summarize(r))
            if name=='hardening' and ratio==.7:
                points,_=branch(p)
                manual=fit(points,.00005,.0009)
                screen(points,manual,r['stiffness'])
                item['manual']=manual.copy()
                r.update(manual=manual,config=dict(specimen='Hardening trap',
                    convention='engineering',kind='synthetic',source='challenges.py'),
                    sha256=hashlib.sha256(repr(p).encode()).hexdigest())
                render(r,folder)
            flow.append(item)
            print(name,ratio,r['status'],r['eligible_count'],r['warnings'])
    (folder/'cases.json').write_text(json.dumps(flow,indent=2,allow_nan=False)+'\n')


def numpy_probe():
    """Repeat the hardening challenge retaining NumPy scalars in the regression."""
    import numpy as np
    e = np.linspace(0,.01,201)
    s = np.where(e < .001, 2e5*e + np.sin(2e4*e), 200 + 3000*(e-.001))
    p = list(zip(range(len(e)),e,s))
    r = study(p,**BOUNDS)
    best = r['cells'][r['score_only']]
    early = fit(p,.00005,.0009)
    assert r['auto'] is None and r['warnings'] and best['crossings']==0
    assert abs(best['E_MPa']-3000)<1e-8 and early['rows']==[60,61]
    print(r['status'],best['lo'],best['hi'],best['E_MPa'],best['crossing_status'],
          early['yield_MPa'],early['rows'])


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--numpy',action='store_true',help='optional NumPy scalar probe')
    if parser.parse_args().numpy:
        numpy_probe()
    else:
        main()
