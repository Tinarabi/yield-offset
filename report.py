"""Generate a local, self-contained decision record."""
import argparse
import hashlib
import html
import json
from pathlib import Path
from offset import read, study, branch, screen, fit, start


def render(result, folder):
    config = result['config']
    cells = result['cells']
    # The initial plot is also the reset state. A visible selection can be a
    # diagnostic proposal even when there is no automatic estimate.
    index = result['proposal']
    if index is None:
        index = result['score_only']
    result['initial'] = index
    best = result.get('manual') or (cells[index] if index is not None else None)
    if not best:
        folder.mkdir(exist_ok=True,parents=True)
        (folder/'report.json').write_text(json.dumps(result,allow_nan=False,indent=2)+'\n')
        message = html.escape(' · '.join(result['warnings']))
        (folder/'index.html').write_text(
            '<!doctype html><meta charset="utf-8"><title>No valid interval</title>'
            '<h1>No valid interval</h1><p>'+message+'</p>'
            '<a href="report.json" download>Export decisions</a>')
        print(result['status'],result['warnings'])
        return
    data = [(x,y) for _,x,y,status in result['log'] if status=='loading']
    # Resolve the initial loading region on long measured traces.
    if config.get('kind')=='measured' and all(
            c.get('strain',0)<.009 for c in cells if c):
        data=[pair for pair in data if pair[0]<=.01]
    xmax = max(x for x,y in data)
    xmin = min(0,data[0][0])
    ymin = min(0,min(y for x,y in data))
    ymax = max(y for x,y in data)
    def X(x):
        return 64+536*(x-xmin)/(xmax-xmin)
    def Y(y):
        return 304-228*(y-ymin)/(ymax-ymin)
    def line(c,delta):
        return f"M{X(delta+(ymin-c['b_MPa'])/c['E_MPa']):.2f},304 L{X(delta+(ymax-c['b_MPa'])/c['E_MPa']):.2f},76"
    for c in [*cells,result.get("manual")]:
        if c:
            c['paths']=[line(c,0),line(c,result['delta'])]
            c['band']=[X(c['lo']),X(c['hi'])-X(c['lo'])]
            c['point']=[X(c['strain']),Y(c['yield_MPa'])] if c['crossings'] else [-1,-1]
    curve = ' '.join(f'{X(x):.2f},{Y(y):.2f}' for x,y in data)
    ticks = ''
    for i in range(5):
        x,y=xmin+i*(xmax-xmin)/4,ymin+i*(ymax-ymin)/4
        ticks+=f'<path d="M64 {Y(y)}H600" stroke="#dde2e7"/><text x="{X(x)}" y="327">{x*100:.3g}</text><text x="34" y="{Y(y)+5}">{y:.4g}</text>'
    caption = html.escape(config['convention']+' · '+config['kind'])
    gray = ''
    candidate = cells[result['score_only']] if result['score_only'] is not None else None
    if candidate and candidate['reasons']:
        gray = (f'<rect x="{candidate["band"][0]}" y="76" width="{candidate["band"][1]}" '
                'height="228" fill="#6a737c" opacity=".27"/>')
    if result.get('manual'):
        name = 'Manual fit'
    elif best['reasons']:
        name = 'Rejected fit, no estimate'
    elif result['status']=='conditional':
        name = 'Conditional fit'
    else:
        name = 'Selected fit' if best['crossings']==1 else 'Fit, no unique crossing'
    shade,dot = ('#69777b','#69777b') if name.startswith('Rejected') else ('#1cab90','#b03e1a')
    svg = f'''<svg viewBox="0 0 640 370" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Stress versus strain with elastic fit and shifted crossing" font-family="sans-serif" font-size="16" text-anchor="middle" fill="#13374a">
<rect width="640" height="370" fill="#fff"/>
<text x="320" y="24" font-weight="bold">{caption} · offset {result['delta']*100:.4g}%</text>
<text x="87" y="54">Stress / MPa</text><text id="fitname" x="337" y="54" fill="#007668">{name}</text><text x="510" y="54" fill="#b03e1a">Dashed offset</text>
{ticks}
<clipPath id="frame"><rect x="64" y="76" width="536" height="228"/></clipPath>
<g clip-path="url(#frame)">
{gray}
<rect id="region" x="{best['band'][0]}" y="76" width="{best['band'][1]}" height="228" fill="{shade}" opacity=".16"/>
<polyline points="{curve}" fill="none" stroke="#13374a" stroke-width="3"/>
<path id="fit" d="{best['paths'][0]}" stroke="#007668" stroke-width="2"/>
<path id="offset" d="{best['paths'][1]}" stroke="#b03e1a" stroke-dasharray="6 4" stroke-width="2"/>
<circle id="root" cx="{best['point'][0]}" cy="{best['point'][1]}" r="6" fill="{dot}"/>
</g><text x="320" y="356">Strain / %</text></svg>'''
    compact = json.dumps(result,allow_nan=False,ensure_ascii=True,separators=(',',':'))
    folder.mkdir(exist_ok=True,parents=True)
    (folder/'report.json').write_text(compact+'\n')
    (folder/'curve.svg').write_text(svg+'\n')
    view = Path(__file__).with_name('view.html').read_text()
    if 'start' in result:
        # Records judged with the start check also show the first samples up close.
        section,script = Path(__file__).with_name('start.html').read_text().split('<!--script-->')
        view = view.replace('<!--curve-->',section+'<!--curve-->').replace('</html>',script+'</html>')
    (folder/'index.html').write_text(view.replace('<!--curve-->',svg).replace('/*data*/',compact.replace('<',r'\u003c')))
    yields = [c['yield_MPa'] for c in cells if c and c['crossings']==1]
    print('automatic',result['status'],result['auto'],'warnings',result['warnings'])
    screened = [c['yield_MPa'] for c in cells if c and not c['reasons'] and c['crossings']==1]
    for label,values in [('all',yields),('screened',screened)]:
        print(label,'unique crossings',len(values),'range',(min(values),max(values)) if values else None)


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('file',type=Path,nargs='?',default=None)
    for k in ('sheet','strain','stress','specimen','material','source'):
        p.add_argument('--'+k)
    p.add_argument('--convention',choices=['engineering','true'])
    for k in ('temperature_C','rate_per_s'):
        p.add_argument('--'+k,type=float)
    p.add_argument('--unit',choices=['fraction','percent'])
    p.add_argument('--pressure',choices=['Pa','MPa'])
    p.add_argument('--delta',type=float,default=.002)
    p.add_argument('--low',nargs=2,type=float,default=[0,.0008])
    p.add_argument('--high',nargs=2,type=float,default=[.001,.0026])
    p.add_argument('--manual',nargs=2,type=float,metavar=('LO','HI'),
                   help='additional manual comparison in fractional strain')
    p.add_argument('--preload_MPa',type=float,help='load already removed before the record was set to zero')
    p.add_argument('--out',type=Path)
    args = vars(p.parse_args())
    path = args.pop('file')
    folder = args.pop('out')
    preload = args.pop('preload_MPa')
    # The saved demo keeps the earlier rule, so its files stay reproducible.
    supplied = path is not None
    if path is None:
        path = Path('example.csv')
        args.update(specimen='fixture',material='idealized metal',strain='extension',stress='load_MPa',
                    unit='fraction',pressure='MPa',convention='engineering',kind='synthetic',source='example.csv')
        folder = folder or Path('demo')
    else:
        args['kind']='local input'
        if not all(args[k] for k in ('specimen','material','strain','stress','unit','pressure','convention','source')):
            p.error('supply specimen, material, strain, stress, unit, pressure, convention and source')
        folder = folder or Path('local')
    data = read(path,*(args[k] for k in ('strain','stress','unit','pressure','sheet')))
    result = study(data,args['delta'],args['low'],args['high'],first=supplied,preload=preload)
    if args['manual']:
        pts,_=branch(data)
        try:
            manual=fit(pts,*args['manual'],args['delta'])
        except ValueError as exc:
            p.error(f'invalid manual interval ({exc})')
        screen(pts,manual,result['stiffness'])
        if supplied:
            manual['start']=start(pts,manual,preload)
        result['manual']=manual
    result.update(config=args,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    render(result,folder)
