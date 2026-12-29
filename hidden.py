"""When does a straight later branch pass for the first one? Simulated curves only."""
import argparse
import bisect
import csv
import hashlib
import json
import math
from multiprocessing import Pool
from pathlib import Path
import random

from offset import study

COUNT = 200
CHUNK = 50
SEED = 9102611
END = .008
STRATA = {
    # First branch covers at least 20 sampling steps and the default grid.
    'resolved':        'bilinear, first knee after 20 or more steps',
    'resolved, two knees': 'trilinear, first knee after 20 or more steps',
    'resolved, noise': 'bilinear with 0.5 to 3 MPa Gaussian noise',
    # A steeper branch comes first and is short.
    'under 1 step':    'first knee at 0.1 to 1 step, 2 to 8 times as steep',
    'straddle':        'first knee 0.01 step before, on or after a sample',
    '1 to 5 steps':    'first knee at 1 to 5 steps, 2 to 8 times as steep',
    '5 to 12 steps':   'first knee at 5 to 12 steps, 2 to 8 times as steep',
    'mild':            'first knee at 0.1 to 12 steps, 1.05 to 1.4 times as steep',
    'under 1 step, noise': 'as under 1 step, with 0.5 to 3 MPa Gaussian noise',
    '1 to 5 steps, noise': 'as 1 to 5 steps, with 0.5 to 3 MPa Gaussian noise',
    # The start of the record misleads.
    'late start':      'first samples dropped, original zero kept',
    'rezeroed':        'first samples dropped, then strain and stress set to zero',
    'under load':      'zero strain set after 2 to 40 MPa on the first branch',
    'under load, resolved': 'the same missing load, then 20 or more steps of that branch',
    # The elastic law is not the simple one.
    'softer start':    'first 1 to 8 steps at 0.2 to 0.8 of the modulus',
    'gradual':         'Ramberg-Osgood curve, exponent 5 to 20',
}


def stress(nodes, x):
    """Piecewise linear law through (strain, MPa) nodes. The last piece continues."""
    k = min(max(bisect.bisect_right([a for a,_ in nodes],x)-1,0),len(nodes)-2)
    (a,p),(b,q) = nodes[k:k+2]
    return p+(q-p)*(x-a)/(b-a)


def build(pieces):
    """Nodes from (modulus in MPa, end strain) pairs."""
    nodes = [(0.,0.)]
    for E,end in pieces:
        x,y = nodes[-1]
        nodes.append((end,y+E*(end-x)))
    return nodes


def exact(nodes, branch=0, delta=.002):
    """Offset stress of the law itself. Solve each pair of lines, no samples or fit."""
    (a,p),(b,q) = nodes[branch:branch+2]
    E = (q-p)/(b-a)
    c = p-E*a
    for k in range(branch+1,len(nodes)-1):
        (a,p),(b,q) = nodes[k:k+2]
        H = (q-p)/(b-a)
        if H==E:
            continue
        x = (p-H*a-c+E*delta)/(E-H)
        if x>=a and (x<=b or k==len(nodes)-2):
            return E*(x-delta)+c
    return None


def gradual(E, yield_, n, x):
    """Strain = stress/E + 0.002 (stress/yield)^n. Its 0.2% offset stress is `yield_`."""
    lo,hi = 0.,E*x
    for _ in range(80):
        mid = (lo+hi)/2
        if mid/E+.002*(mid/yield_)**n<x:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


def spread(rng, a, b):
    return math.exp(rng.uniform(math.log(a),math.log(b)))


def draw(name, i, seed=SEED):
    """One law, its sampling step and phase. Random streams are keyed by curve."""
    rng = random.Random(f'{seed}/law/{name}/{i}')
    E = spread(rng,30e3,250e3)
    phase = rng.random()
    law = dict(E=E,phase=phase,drop=0.,shift=False,load=0.,noise=0.,true_branch=0)
    base = name.split(',')[0]
    if base=='resolved' or name=='under load, resolved':
        knee = rng.uniform(.0014,.003)
        law['h'] = h = spread(rng,2e-5,min(1e-4,knee/20))
        pieces = [(E,knee)]
        if 'two' in name:
            pieces.append((E*rng.uniform(.1,.5),knee+rng.uniform(.0005,.002)))
        law['pieces'] = pieces+[(E*rng.uniform(.005,.05),END)]
        law['steps'] = knee/h
        if base=='under load':
            law['load'] = rng.uniform(2,40)
            law['pieces'] = [(e,end+law['load']/E) for e,end in pieces]+[(E*rng.uniform(.005,.05),END+law['load']/E)]
    elif base=='gradual':
        law['h'] = spread(rng,2e-5,1e-4)
        law['curve'] = [E,E*rng.uniform(.0015,.003),rng.uniform(5,20)]
        law['steps'] = None
    elif base=='softer start':
        h = law['h'] = spread(rng,2e-5,6e-5)
        law['steps'] = m = rng.uniform(1,8)
        law['pieces'] = [(E*rng.uniform(.2,.8),m*h),(E,rng.uniform(.002,.003)),(E*rng.uniform(.005,.05),END)]
        law['true_branch'] = 1
    else:
        h = law['h'] = spread(rng,2e-5,1e-4 if base!='5 to 12 steps' and base!='mild' else 4e-5)
        ratio = rng.uniform(1.05,1.4) if base=='mild' else spread(rng,2,8)
        m = (rng.uniform(.1,1) if base=='under 1 step' else rng.uniform(5,12) if base=='5 to 12 steps'
             else rng.uniform(.1,12) if base=='mild' else rng.uniform(1,5))
        if base=='straddle':
            m = phase+rng.choice([1,2,3,4])+rng.choice([-.01,0,.01])
        law['steps'],law['ratio'] = m,ratio
        law['pieces'] = [(E,m*h),(E/ratio,rng.uniform(.0025,.0035)),(E*rng.uniform(.005,.03),END)]
        if base in ('late start','rezeroed'):
            law['drop'] = m*h
            law['shift'] = base=='rezeroed'
        if base=='under load':
            # The missing load lies on the first branch.
            law['load'] = rng.uniform(2,40)
            law['pieces'] = [(E,law['load']/E+m*h),*law['pieces'][1:]]
    if 'noise' in name:
        law['noise'] = rng.uniform(.5,3)
    return law


def sample(name, i, law, half=False, seed=SEED):
    """Rows as a user would supply them. Also the true modulus and offset stress."""
    h = law['h']
    phase = (law['phase']+(.5 if half else 0))%1
    if 'curve' in law:
        f,truth = lambda x:gradual(*law['curve'],x),law['curve'][1]
    else:
        nodes = build(law['pieces'])
        f,truth = lambda x:stress(nodes,x),exact(nodes,law['true_branch'])
    x_load = law['load']/law['E']
    # Dropping starts at the first grid sample on or after the first knee.
    xs = [(phase+j)*h+x_load for j in range(int(END/h)+1)]
    xs = [x for x in xs if law['drop']<=x<=END+x_load]
    if law['load']:
        xs = [x-phase*h for x in xs]
    x0,y0 = (xs[0],f(xs[0])) if law['shift'] else (x_load,0.)
    rng = random.Random(f'{seed}/noise/{name}/{i}/{int(half)}')
    rows = [(j+1,x-x0,f(x)-y0+(rng.gauss(0,law['noise']) if law['noise'] else 0.)) for j,x in enumerate(xs)]
    return rows,truth


FIELDS = ('stratum','curve','steps','h','phase','ratio','noise_MPa','E_true_MPa','offset_true_MPa',
          'status','label','findings','E_fit_MPa','offset_fit_MPa','low_MPa','high_MPa',
          'before','E_before_MPa','half_status','half_label','half_E_fit_MPa')


def one(task):
    name,i,seed = task
    law = draw(name,i,seed)
    out = {}
    for half in (False,True):
        rows,truth = sample(name,i,law,half,seed)
        r = study(rows)
        c = r['cells'][r['proposal']] if r['proposal'] is not None else None
        got = dict(status=r['status'],label=r['start']['label'],
                   E_fit_MPa=c['E_MPa'] if c else None)
        if half:
            out.update({'half_'+k:v for k,v in got.items()})
            continue
        k = r['conditional']
        lo,hi = k['unknown_modulus']['yield_MPa'] if k else (None,None)
        old = study(rows,first=False)
        out.update(got,stratum=name,curve=i,steps=law['steps'],h=law['h'],phase=law['phase'],
                   ratio=law.get('ratio'),noise_MPa=law['noise'],E_true_MPa=law['E'],
                   offset_true_MPa=truth,findings='+'.join(r['start']['findings']),
                   offset_fit_MPa=c['yield_MPa'] if c else None,low_MPa=lo,high_MPa=hi,
                   before=old['status'],E_before_MPa=old['cells'][old['proposal']]['E_MPa'] if old['proposal'] is not None else None)
    return {k:out[k] for k in FIELDS}


PAIR = ('kind','pair','steps','ratio','largest_sample_difference_MPa','status_plain','status_hidden',
        'label_plain','label_hidden','E_plain_MPa','E_hidden_MPa','E_fit_MPa')


def pair(task):
    """Two laws, one record. The plain law starts on the segment, the other much steeper."""
    kind,i,seed = task
    rng = random.Random(f'{seed}/pair/{kind}/{i}')
    E,h,ratio = spread(rng,30e3,120e3),spread(rng,2e-5,1e-4),spread(rng,2,8)
    late = [(E,rng.uniform(.0014,.003)),(E*rng.uniform(.005,.05),END+20*h)]
    count = int(END/h)
    if kind=='between samples':
        # Rise steeply, wait, and rejoin the plain law at sample 1.
        m = rng.uniform(.1,.9)/ratio
        plain,hidden = build(late),build([(E*ratio,m*h),(E*(1-ratio*m)/(1-m),h),*late])
        records = [[(j+1,j*h,stress(law,j*h)) for j in range(count)] for law in (plain,hidden)]
    else:
        # The steep branch ends before the record is set to zero.
        m = rng.randint(1,10)
        plain = build(late)
        hidden = build([(E*ratio,m*h)]+[(e,x+m*h) for e,x in late])
        y0 = stress(hidden,m*h)
        records = [[(j+1,j*h,stress(plain,j*h)) for j in range(count)],
                   [(j+1,j*h,stress(hidden,(j+m)*h)-y0) for j in range(count)]]
    a,b = map(study,records)
    c = a['cells'][a['proposal']] if a['proposal'] is not None else None
    return dict(zip(PAIR,(kind,i,m,ratio,max(abs(p[2]-q[2]) for p,q in zip(*records)),a['status'],b['status'],
        a['start']['label'],b['start']['label'],E,E*ratio,c['E_MPa'] if c else None)))


def wilson(k, n):
    """95% interval for a proportion over independent curves."""
    if not n:
        return None
    z,p = 1.959963984540054,k/n
    mid,half = p+z*z/(2*n),z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
    return [(mid-half)/(1+z*z/n),(mid+half)/(1+z*z/n)]


def table(rows):
    """Counts per stratum. Accepted error and abstention are kept apart."""
    result = []
    for name in STRATA:
        g = [r for r in rows if r['stratum']==name]
        if not g:
            continue
        def errors(status,value):
            return [abs(r[value]/r['E_true_MPa']-1) for r in g if r[status]=='accepted']
        now,old,half = errors('status','E_fit_MPa'),errors('before','E_before_MPa'),errors('half_status','half_E_fit_MPa')
        stress_error = [abs(r['offset_fit_MPa']/r['offset_true_MPa']-1) for r in g
                        if r['status']=='accepted' and r['offset_true_MPa']]
        held = [r for r in g if r['status']=='conditional']
        ranged = [r for r in held if None not in (r['low_MPa'],r['high_MPa'],r['offset_true_MPa'])]
        inside = sum(r['low_MPa']*(1-1e-9)<=r['offset_true_MPa']<=r['high_MPa']*(1+1e-9) for r in ranged)
        result.append(dict(stratum=name,law=STRATA[name],curves=len(g),
            before_accepted=len(old),before_wrong=sum(e>.05 for e in old),
            accepted=len(now),accepted_95=wilson(len(now),len(g)),
            accepted_wrong=sum(e>.05 for e in now),accepted_wrong_95=wilson(sum(e>.05 for e in now),len(g)),
            accepted_with_softer_start=sum(r['status']=='accepted' and r['label']=='softer start' for r in g),
            largest_modulus_error=max(now,default=None),largest_offset_error=max(stress_error,default=None),
            conditional=len(held),
            abstained=len(g)-len(now)-len(held),
            other={k:sum(r['status']==k for r in g) for k in ('ambiguous','insufficient','no_crossing','multiple_crossings')},
            labels={k:sum(r['label']==k for r in g) for k in sorted({r['label'] for r in g})},
            range_known=len(ranged),range_holds_truth=inside,
            half_step_accepted=len(half),half_step_wrong=sum(e>.05 for e in half),
            half_step_status_changed=sum(r['status']!=r['half_status'] for r in g)))
    return result


def match(rows):
    return {k:dict(pairs=len(g),same_status_and_label=sum(r['status_plain']==r['status_hidden'] and
            r['label_plain']==r['label_hidden'] for r in g),accepted=sum(r['status_plain']=='accepted' for r in g),
            largest_sample_difference_MPa=max(r['largest_sample_difference_MPa'] for r in g))
            for k in ('between samples','before zero') for g in [[r for r in rows if r['kind']==k]]}


def run(folder, count=COUNT, seed=SEED, jobs=1):
    """Write chunks atomically, so an interrupted run resumes."""
    parts = folder/'parts'
    parts.mkdir(parents=True,exist_ok=True)
    # Chunks from other code are never reused.
    code = hashlib.sha256(b''.join(Path(__file__).with_name(f).read_bytes() for f in ('hidden.py','offset.py'))).hexdigest()[:12]
    rows = []
    with Pool(jobs) as pool:
        for n,name in enumerate(STRATA):
            for first in range(0,count,CHUNK):
                last = min(count,first+CHUNK)
                part = parts/f'{code}-{seed}-{n}-{first}-{last}.json'
                if not part.exists():
                    done = pool.map(one,[(name,i,seed) for i in range(first,last)],chunksize=5)
                    tmp = part.with_suffix('.tmp')
                    tmp.write_text(json.dumps(done,allow_nan=False))
                    tmp.replace(part)
                rows += json.loads(part.read_text())
        pairs = pool.map(pair,[(k,i,seed) for k in ('between samples','before zero') for i in range(count//2)])
    return rows,pairs


def write(path, fields, rows):
    with path.open('w',newline='') as f:
        w = csv.DictWriter(f,fields,lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def save(rows, pairs, folder, seed):
    folder.mkdir(parents=True,exist_ok=True)
    write(folder/'grid.csv',FIELDS,rows)
    write(folder/'pairs.csv',PAIR,pairs)
    t = table(rows)
    (folder/'summary.json').write_text(json.dumps(dict(kind='simulated',seed=seed,delta=.002,ratio=.7,
        wrong='modulus error above 5%',strata=t,pairs=match(pairs)),indent=2,allow_nan=False)+'\n')
    print(json.dumps(match(pairs)))
    print('stratum · curves · before accepted (wrong) · now accepted (wrong) · conditional · abstained · half step accepted (wrong)')
    for r in t:
        print(r['stratum'],'·',r['curves'],'·',r['before_accepted'],f"({r['before_wrong']})",'·',
              r['accepted'],f"({r['accepted_wrong']})",'·',r['conditional'],'·',r['abstained'],'·',
              r['half_step_accepted'],f"({r['half_step_wrong']})",'·',r['labels'],
              r['largest_modulus_error'],r['largest_offset_error'],r['range_holds_truth'],r['range_known'])


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--count',type=int,default=COUNT)
    p.add_argument('--seed',type=int,default=SEED)
    p.add_argument('--jobs',type=int,default=1)
    p.add_argument('--out',type=Path,default=Path('start'))
    p.add_argument('--parts',type=Path,default=Path('local/hidden'))
    a = p.parse_args()
    save(*run(a.parts,a.count,a.seed,a.jobs),a.out,a.seed)
