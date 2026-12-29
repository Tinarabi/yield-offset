"""Measured decisions with and without the start check, for all 17 specimens."""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import zipfile

from measured import DIGEST, SERIES, blocks
from offset import study, workbook
from report import render

RATIOS = (.6,.7,.8)


def specimens(path):
    if path.stat().st_size>10_000_000 or hashlib.sha256(path.read_bytes()).hexdigest()!=DIGEST:
        raise ValueError('expected the exact Zenodo 21993433 processed archive')
    with zipfile.ZipFile(path) as archive:
        for series,(temp,rate,n) in SERIES.items():
            name,=[k for k in archive.namelist() if '/'+series+'_EX01-HCT590X-' in k]
            if archive.getinfo(name).file_size>5_000_000:
                raise ValueError('unexpected workbook size')
            sheet = 'HCT590X_1,5mm_0,001' if series=='TS08' else 'Tabelle1'
            rows = list(workbook(io.BytesIO(archive.read(name)),sheet))
            for no,label,data in blocks(rows,n):
                yield f'{series}-{no}',dict(temperature_C=temp,rate_per_s=rate,workbook=name,
                                           sheet=sheet,block=no,label=label),data


def choice(r):
    """The screened window, whether or not it may be called an estimate."""
    if r['proposal'] is None:
        return None
    c = r['cells'][r['proposal']]
    return dict(index=r['proposal'],fit_rows=c['fit_rows'],E_MPa=c['E_MPa'],b_MPa=c['b_MPa'],
                rows=c.get('rows'),yield_MPa=c['yield_MPa'])


def run(path, folder):
    results = []
    for key,config,data in specimens(path):
        decisions = {}
        for ratio in RATIOS:
            old,new = study(data,ratio=ratio,first=False),study(data,ratio=ratio)
            decisions[str(ratio)] = dict(before=old['status'],after=new['status'],window=choice(new),
                start=new['start'],conditional=new['conditional'],warnings=new['warnings'])
            if ratio==.7:
                new.update(config=dict(specimen=key,material='HCT590X',convention='engineering',kind='measured',
                    source='Böhnke et al., Zenodo 21993433, CC BY-SA 4.0',archive_sha256=DIGEST,**config),
                    sha256=hashlib.sha256(repr(data).encode()).hexdigest())
                render(new,folder/key)
        i,x,y = data[0]
        results.append(dict(id=key,first_row=i,first_strain=x,first_MPa=y,decisions=decisions))
    counts = {str(q):{when:dict(sorted(Counter(r['decisions'][str(q)][when] for r in results).items()))
                      for when in ('before','after')} for q in RATIOS}
    Path('measured/start.json').write_text(json.dumps(dict(kind='measured',archive_sha256=DIGEST,
        source='Böhnke et al., Zenodo 21993433 v2, CC BY-SA 4.0',specimens=len(results),
        counts=counts,results=results),indent=2,allow_nan=False)+'\n')
    print('specimen · first strain (%) and stress (MPa) · before > after at 0.6, 0.7, 0.8 · label at 0.7')
    for r in results:
        d = r['decisions']
        print(r['id'],'·',f"{100*r['first_strain']:.4f}",f"{r['first_MPa']:.2f}",'·',
              ' / '.join(d[str(q)]['before']+' > '+d[str(q)]['after'] for q in RATIOS),'·',d['0.7']['start']['label'])
    print(json.dumps(counts))


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('archive',type=Path)
    p.add_argument('--out',type=Path,default=Path('local/start'))
    a = p.parse_args()
    run(a.archive,a.out)
