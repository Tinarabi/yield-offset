"""Resample independent specimens within each of two conditions."""
import argparse
import json
import random
import statistics
from pathlib import Path


def compare(reports,index,seed=609):
    seen, groups = set(), {}
    common = None
    if not 0<=index<81:
        raise ValueError('window index must be 0 to 80')
    for r in reports:
        c = r['config']
        identity = c['specimen']
        group = (c['temperature_C'],c['rate_per_s'])
        window = r['cells'][index]
        if identity in seen or r['sha256'] in seen or None in group or group[1]<=0:
            raise ValueError('require distinct specimens, files and complete conditions')
        if not window or window['crossings']!=1:
            raise ValueError('unresolved crossing')
        seen.update((identity,r['sha256']))
        key = (c['material'],c['convention'],c['kind'],r['delta'],window['lo'],window['hi'])
        if common and key!=common:
            raise ValueError('incompatible reports')
        common = key
        groups.setdefault(group,[]).append(window['yield_MPa'])
    if len(groups)!=2 or min(map(len,groups.values()))<2:
        raise ValueError('need two groups and independent replicates')
    a,b = groups.values()
    rng = random.Random(seed)
    def draw(g):
        return statistics.fmean(rng.choices(g,k=len(g)))
    diffs = sorted(draw(b)-draw(a) for _ in range(4000))
    return dict(conditions_C_per_s=list(groups),counts=[len(a),len(b)],seed=seed,
                window=index,second_minus_first_MPa=statistics.fmean(b)-statistics.fmean(a),
                percentile95_MPa=[diffs[100],diffs[3899]])


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('window',type=int)
    p.add_argument('reports',type=Path,nargs='+')
    args=p.parse_args()
    print(json.dumps(compare([json.loads(f.read_text()) for f in args.reports],args.window)))
