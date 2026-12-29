"""Reproduce the fixed HCT590X comparison from the unmodified processed ZIP."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

from compare import compare
from challenges import summarize
from offset import branch, study, workbook
from report import render

DIGEST = 'c2bf085333e30cdcd0c318fe0a43eace6ed0ac844f775c6a876808ec9250f84f'
SERIES = {'TS05': (23,.01,5), 'TS08': (23,.001,3),
          'TS11': (100,.01,3), 'TS12': (150,.01,3), 'TS13': (200,.01,3)}
WINDOW = 31


def blocks(rows, count):
    """Use physical rows and the repeated stress/strain blocks of this record."""
    if [r[0] for r in rows[:3]] != [1,2,3]:
        raise ValueError('missing headers')
    for number,(label,y,x) in enumerate([('B','D','E'),('H','J','K'),('N','P','Q'),
                                         ('T','V','W'),('Z','AB','AC')][:count],1):
        title=rows[0][1].get(label,'')
        if ('HCT590X' not in title or rows[1][1].get(y)!='Spannung σ'
            or rows[1][1].get(x)!='Dehnung ε' or rows[2][1].get(y,'').lower()!='mpa'
            or rows[2][1].get(x)!='%'):
            raise ValueError(f'check specimen header and units in block {number}')
        data=[]
        for i,row in rows[3:]:
            a,b=row.get(x),row.get(y)
            data.append((i,float(a)/100 if a else float('nan'),float(b) if b else float('nan')))
        while data and all(rows[len(data)+2][1].get(k) is None for k in (x,y)):
            data.pop()
        yield number,title,data


def run(path,folder,preload=None):
    if path.stat().st_size>10_000_000 or hashlib.sha256(path.read_bytes()).hexdigest()!=DIGEST:
        raise ValueError('expected the exact Zenodo 21993433 processed archive')
    folder.mkdir(exist_ok=True,parents=True)
    records,summary={},[]
    with zipfile.ZipFile(path) as archive:
        for series,(temp,rate,n) in SERIES.items():
            name,=[k for k in archive.namelist() if '/'+series+'_EX01-HCT590X-' in k]
            if archive.getinfo(name).file_size>5_000_000:
                raise ValueError('unexpected workbook size')
            sheet='HCT590X_1,5mm_0,001' if series=='TS08' else 'Tabelle1'
            rows=list(workbook(io.BytesIO(archive.read(name)),sheet))
            records[series]=[]
            for no,label,data in blocks(rows,n):
                key=f'{series}-{no}'
                start=0 if preload is None else next((j for j,(_,_,v) in enumerate(data) if v>=preload),len(data))
                r=study(data[start:],first=False)
                r['log']=[[*row[:3],'before preload'] for row in branch(data[:start])[1]]+r['log']
                if start:
                    r['warnings'].append(f'skipped {start} rows before {preload} MPa')
                config=dict(specimen=key,material='HCT590X',convention='engineering',
                            kind='measured',temperature_C=temp,rate_per_s=rate,
                            source='Böhnke et al., Zenodo 21993433, CC BY-SA 4.0',
                            workbook=name,sheet=sheet,block=no,label=label,archive_sha256=DIGEST)
                r.update(config=config,sha256=hashlib.sha256(repr(data).encode()).hexdigest())
                c=r['cells'][WINDOW]
                first_bad=next(([i,why] for i,x,y,why in r['log']
                                if why not in ('loading','before preload')),None)
                rows=[i for i,x,y,why in r['log'] if why=='loading']
                window_rows=[i for i,x,y,why in r['log']
                             if why=='loading' and r['lows'][4]<=x<=r['highs'][3]]
                sensitivity={}
                for ratio in (.6,.8):
                    alt=study(data[start:],ratio=ratio,first=False)
                    selected=alt['auto']
                    sensitivity[str(ratio)]=dict(status=alt['status'],index=selected,
                        yield_MPa=alt['cells'][selected]['yield_MPa'] if selected is not None else None)
                summary.append(dict(id=key,locked=c,locked_rows=window_rows,sensitivity=sensitivity,
                                    locked_status=c['crossing_status'] if c else r['reasons'][WINDOW][0],
                                    loading=[rows[0],rows[-1]] if rows else [],
                                    stopped=first_bad,**summarize(r)))
                if c and c['crossings']==1:
                    records[series].append(r)
                render(r,folder/key)
    contrasts={k:compare(records['TS05']+group,WINDOW)
               for k,group in records.items() if k!='TS05' and min(len(records['TS05']),len(group))>=2}
    (folder/'comparison.json').write_text(json.dumps(dict(window=WINDOW,preload_MPa=preload,results=summary,
        contrasts=contrasts),indent=2,allow_nan=False)+'\n')
    print(json.dumps(contrasts,indent=2))
    print('preload',preload,'MPa · loaded rows · break · numerical / screened · decision · locked')
    for d in summary:
        print(d['id'],d['loading'],d['stopped'],d['valid_count'],d['eligible_count'],
              d['status'],d['auto']['rows'] if d['auto'] else d['warnings'],
              d['locked_rows'],d['locked_status'])
    # Keep both the original locked measurements and the revised choices.
    # Compact flow excludes the raw arrays, plot paths and source workbook.
    for d in summary:
        if d['locked']:
            for key in ('paths','band','point'):
                d['locked'].pop(key,None)
    (folder/'flow.json').write_text(json.dumps(dict(preload_MPa=preload,archive_sha256=DIGEST,
        source='Böhnke et al., Zenodo 21993433 v2, CC BY-SA 4.0',
        window=WINDOW,results=summary,contrasts=contrasts),indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('archive',type=Path)
    parser.add_argument('--out',type=Path,default=Path('local/measured'))
    args=parser.parse_args()
    run(args.archive,args.out)
    run(args.archive,args.out/"preload",20)
    Path('measured').mkdir(exist_ok=True)
    for source,name in [(args.out,'flow'),(args.out/'preload','preload')]:
        (Path('measured')/(name+'.json')).write_bytes((source/'flow.json').read_bytes())
