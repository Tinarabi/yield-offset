"""Engineering or true stress on the first continuously increasing strain branch."""
import csv
import math
import re
import statistics as stats
import xml.etree.ElementTree as ET
import zipfile


def workbook(path, sheet):
    """Read plain OOXML worksheets. Keep physical worksheet row numbers."""
    with zipfile.ZipFile(path) as book:
        if sum(f.file_size for f in book.infolist()) > 25_000_000:
            raise ValueError('workbook too large')
        def xml(name):
            raw = book.read(name)
            if b'<!' in raw.replace(b'\x00', b''):
                raise ValueError('unsupported XML declaration')
            return ET.fromstring(raw)
        def string(cell):
            return ''.join(t.text or '' for t in cell.iterfind('.//{*}t'))
        strings = [string(i) for i in xml('xl/sharedStrings.xml')] if 'xl/sharedStrings.xml' in book.namelist() else []
        ids = {e.attrib['name']: next(v for k,v in e.attrib.items() if k.endswith('}id'))
               for e in xml('xl/workbook.xml').iterfind('.//{*}sheet')}
        if sheet not in ids:
            raise ValueError(f'choose --sheet from {list(ids)}')
        target = next(e.attrib['Target'] for e in xml('xl/_rels/workbook.xml.rels') if e.attrib['Id']==ids[sheet])
        table = xml(target[1:] if target.startswith('/') else 'xl/'+target)
        for row in table.iterfind('.//{*}sheetData/{*}row'):
            values = {}
            for c in row:
                if c.find('{*}f') is not None:
                    raise ValueError('export formulae as values first')
                key = re.fullmatch(r'([A-Z]+)\d+', c.attrib['r'])[1]
                kind, v = c.get('t'), c.findtext('{*}v')
                values[key] = strings[int(v)] if kind=='s' else string(c) if kind=='inlineStr' else v
            yield int(row.attrib['r']), values


def read(path, strain, stress, unit, pressure, sheet=None):
    if path.stat().st_size > 10_000_000:
        raise ValueError('file exceeds 10 MB')
    if unit not in ('percent','fraction') or pressure not in ('Pa','MPa') or stress==strain:
        raise ValueError('check units and column mapping')
    if path.suffix.lower()=='.xlsx':
        rows = list(workbook(path, sheet))
    elif path.suffix.lower()=='.csv' and not sheet:
        with path.open(encoding='utf-8-sig', newline='') as f:
            rows = [(i,dict(enumerate(r))) for i,r in enumerate(csv.reader(f, strict=True),1)]
    else:
        raise ValueError('select CSV or XLSX with a sheet')
    def key(label):
        if not rows or list(rows[0][1].values()).count(label)!=1:
            raise ValueError('expected one header '+label)
        return next(k for k,v in rows[0][1].items() if v==label)
    x,y = key(strain),key(stress)
    def number(v):
        try:
            return float(v)
        except (ValueError,TypeError):
            return math.nan
    return [(i,number(r.get(x))/(100 if unit=='percent' else 1),
             number(r.get(y))/(1e6 if pressure=='Pa' else 1)) for i,r in rows[1:]]


def branch(data):
    steps = [b[1]-a[1] for a,b in zip(data,data[1:]) if b[1]>a[1] and math.isfinite(b[1]-a[1])]
    gap = 5*stats.median(steps) if steps else 0
    kept, log = [], []
    stopped = False
    for i,x,y in data:
        issue = None
        if not math.isfinite(x) or not math.isfinite(y):
            issue = 'nonfinite'
        elif abs(x)>2 or abs(y)>1e5:
            issue = 'check units'
        elif kept and x<=kept[-1][1]:
            issue = 'unloading or duplicate'
        elif kept and (x-kept[-1][1]>gap or i!=kept[-1][0]+1):
            issue = 'gap'
        if not stopped and not issue:
            kept.append((i,x,y))
            decision = 'loading'
        else:
            decision = 'after break' if stopped else issue
            stopped = True
        log.append([i,x if math.isfinite(x) else None,y if math.isfinite(y) else None,decision])
    return kept,log


def fit(points, lo, hi, delta=.002):
    if not (math.isfinite(delta) and delta>0 and lo<hi):
        raise ValueError('invalid offset or bounds')
    window = [(x,y) for _,x,y in points if lo<=x<=hi]
    n = len(window)
    if n<5:
        raise ValueError('need five samples per window')
    E,b = stats.linear_regression(*zip(*window))
    trim = stats.linear_regression(*zip(*window[1:-1])).slope
    if E<=0:
        raise ValueError('nonpositive modulus')
    errors = [y-E*x-b for x,y in window]
    roots = []
    for (i,x,y),(j,u,v) in zip(points,points[1:]):
        p,q = y-E*(x-delta)-b,v-E*(u-delta)-b
        # An exact endpoint can miss zero after rounding the fitted intercept.
        for_u = 16*math.ulp(max(abs(v),abs(E*(u-delta)),abs(b)))
        for_x = 16*math.ulp(max(abs(y),abs(E*(x-delta)),abs(b)))
        if abs(p)<=for_x:
            p=0.
        if abs(q)<=for_u:
            q=0.
        if p>0>=q:
            t = p/(p-q)
            if x+t*(u-x)>=max(hi,delta):
                roots.append(dict(rows=[i,j],strain=x+t*(u-x),yield_MPa=y+t*(v-y)))
    return dict(lo=lo,hi=hi,n=n,E_MPa=E,b_MPa=b,
                crossing_status=('no_crossing' if not roots else
                                 'multiple_crossings' if len(roots)>1 else 'unique'),
                trim_change=trim/E-1,rms_MPa=math.sqrt(stats.mean(z*z for z in errors)),
                runs=1+sum((x>0)!=(y>0) for x,y in zip(errors,errors[1:])),
                crossings=len(roots), **(roots[0] if roots else dict(yield_MPa=None)))


def stiffness(points, ratio):
    """First sustained loss of tangent stiffness on the continuous loading branch."""
    if not 0 < ratio < 1:
        raise ValueError('stiffness ratio must lie between zero and one')
    slopes = [stats.linear_regression(*zip(*(r[1:] for r in points[j:j+5]))).slope
              for j in range(len(points)-4)]
    peak = 0.
    boundary = None
    for j in range(1,len(slopes)-1):
        m = stats.median(slopes[j-1:j+2])
        if peak > 0 and m < ratio*peak:
            # First row of the central five-point block, not a fitted breakpoint.
            boundary = j
            break
        peak = max(peak,m)
    return dict(loss_ratio=ratio,reference_MPa=peak,
                boundary_row=points[boundary][0] if boundary is not None else None,
                boundary_strain=points[boundary][1] if boundary is not None else None,
                possible_toe=bool(peak and slopes[0]<.8*peak))


def screen(points, c, evidence):
    """Reasons are independent of whether the offset line intersects the curve."""
    window = [(i,x) for i,x,y in points if c['lo']<=x<=c['hi']]
    (a,x),(b,y) = window[0], window[-1]
    span = y-x
    spacing = stats.median(t-s for (_,s),(_,t) in zip(window, window[1:]))
    c.update(fit_rows=[a,b],span=span)
    reasons = []
    limit = evidence['boundary_strain']
    ref = evidence['reference_MPa']
    if limit is None:
        reasons.append('no resolved stiffness loss')
    elif y > limit:
        reasons.append('extends beyond early stiffness limit')
    if not ref or abs(c['E_MPa']/ref-1)>.2:
        reasons.append('slope disagrees with early reference')
    if span < max(.6*(c['hi']-c['lo']), 3*spacing):
        reasons.append('insufficient strain span')
    if abs(c['trim_change'])>.12:
        reasons.append('sensitive to endpoint removal')
    if c['rms_MPa']>.05*c['E_MPa']*span:
        reasons.append('large relative residual')
    c['reasons'] = reasons
    return reasons


def noise(window):
    """Robust sample noise in MPa from the distance of each point to its neighbours' chord."""
    d = []
    for (a,p),(x,y),(b,q) in zip(window,window[1:],window[2:]):
        w = (b-x)/(b-a)
        d.append(abs(y-w*p-(1-w)*q)/math.sqrt(1+w*w+(1-w)**2))
    return stats.median(d)/.6745 if d else 0.


# Labels that leave the first branch open. A softer start is seen, so it only warns.
OPEN = ('steeper start','unseen start','start not testable')


def start(points, c, preload=None):
    """Do the first five samples follow the segment, back to the recorded zero?

    This uses recorded samples alone. It cannot see a branch that fits between two
    samples and rejoins the segment, or one removed before the record was zeroed.
    """
    head = [(x,y) for _,x,y in points[:5]]
    x0,y0 = head[0]
    E = c['E_MPa']
    window = [(x,y) for _,x,y in points if c['lo']<=x<=c['hi']]
    s = noise(window)
    span = head[-1][0]-x0
    allow = lambda dx: .05*E*dx+3*math.sqrt(2)*s
    excess = [(y-y0)-E*(x-x0) for x,y in head[1:]]
    steep = max(e-allow(x-x0) for e,(x,_) in zip(excess,head[1:]))>0
    soft = max(-e-allow(x-x0) for e,(x,_) in zip(excess,head[1:]))>0
    # Load already present, or recorded too late to reach the unloaded state.
    level = .05*E*span+3*s
    step = head[1][0]-x0
    joins = -1e-12<=x0<=step*(1+1e-9) and y0-E*x0<=level
    soft = soft or (x0>0 and E*x0-y0>level)
    unseen = bool(preload) or (y0>level and not joins)
    # The whole segment, extended to the recorded zero, averages the noise. Load left
    # over there was gained on something steeper, or the strain zero is late.
    mean = stats.fmean(x for x,_ in window)
    zero = min(x0,0.)
    error = s*math.sqrt(1/len(window)+(zero-mean)**2/sum((x-mean)**2 for x,_ in window))
    spare = E*zero+c['b_MPa']
    steep = steep or (not unseen and spare>.05*E*span+3*error)
    # The test must be able to show a first branch twice as steep over these samples.
    weak = allow(span)>E*span
    found = [k for k,v in [('steeper start',steep),('unseen start',unseen),
                           ('start not testable',weak),('softer start',soft)] if v]
    spans = []
    if unseen:
        low = min(0.,x0) if x0>0 else x0-max(y0,0)/E
        spans.append(dict(kind='before the first sample',lo=low-(preload or 0)/E,hi=x0,
                          rows=[None,points[0][0]]))
    if steep:
        last = max(k for k,((x,y),(u,v)) in enumerate(zip(head,head[1:]))
                   if k==0 or v-y-E*(u-x)>allow(u-x))
        spans.append(dict(kind='steeper than the segment',lo=x0,hi=head[last+1][0],
                          rows=[points[0][0],points[last+1][0]]))
    secants = [(y-y0-3*math.sqrt(2)*s)/(x-x0) for x,y in head[1:]]
    return dict(label=found[0] if found else 'start follows segment',findings=found,
                first_row=points[0][0],first_strain=x0,first_MPa=y0,preload_MPa=preload,
                first_step=step,noise_MPa=s,excess_MPa=max(excess,key=abs),
                allowed_MPa=allow(span),load_at_zero_MPa=spare,initial_at_least_MPa=max(E,*secants),
                unresolved=spans)


def unknown(points, least, delta):
    """Offset stress for every first modulus from `least` upward, through the first sample.

    The steepest line is vertical at strain x0 + delta. No upper modulus is assumed.
    Each end is the recorded stress beyond the crossing, so a knee between rows stays inside.
    """
    _,x0,y0 = points[0]
    low = high = None
    for (_,x,y),(_,u,v) in zip(points,points[1:]):
        if low is None and u>=x0+delta:
            low = y
        if low is not None and v-y0<=least*(u-x0-delta):
            high = v
            break
    return dict(initial_at_least_MPa=least,yield_MPa=[low,high])


def study(data, delta=.002, low=(0,.0008), high=(.001,.0026), *, ratio=.7, first=True, preload=None):
    """Choose a window. With first=False, repeat the earlier rule without the start check."""
    if len(data)<3:
        raise ValueError('at least three input rows required to audit loading')
    if not math.isfinite(delta) or delta<=0:
        raise ValueError('invalid offset')
    if preload is not None and not (math.isfinite(preload) and preload>=0):
        raise ValueError('invalid preload')
    points, log = branch(data)
    def grid(a,b):
        if not (math.isfinite(a) and math.isfinite(b) and a<b):
            raise ValueError('grid range')
        return [round(a+i*(b-a)/8,14) for i in range(9)]
    lows,highs = grid(*low),grid(*high)
    evidence = stiffness(points,ratio)
    cells, reasons = [], []
    for hi in highs:
        for lo in lows:
            try:
                c = fit(points,lo,hi,delta)
            except ValueError as exc:
                cells.append(None)
                reasons.append([str(exc)])
            else:
                cells.append(c)
                reasons.append(screen(points,c,evidence))
                if first:
                    c['start'] = start(points,c,preload)
    valid = [i for i,c in enumerate(cells) if c]
    def loss(i):
        c = cells[i]
        return c['rms_MPa']/(c['E_MPa']*(c['hi']-c['lo']))+abs(c['trim_change'])
    legacy = min(valid,key=loss,default=None)
    eligible = [i for i in valid if not reasons[i]]
    proposal = min(eligible,key=loss,default=None)
    warnings = []
    if evidence['possible_toe']:
        warnings.append('possible toe')
    if len(points)<len(data):
        warnings.append(f'branch stopped at row {log[len(points)][0]} ({log[len(points)][3]})')
    if proposal is None:
        status = 'ambiguous' if valid else 'insufficient'
        why = reasons[legacy] if valid else sorted({r for rs in reasons for r in rs})
        warnings.append('automatic '+status+' · '+' / '.join(why))
    else:
        status = cells[proposal]['crossing_status']
        status = 'accepted' if status=='unique' else status
        if status!='accepted':
            warnings.append('automatic '+status.replace('_',' '))
    extra = {}
    if first:
        seen = cells[proposal]['start'] if proposal is not None else None
        extra = dict(start=seen or dict(label='no segment',findings=[],unresolved=[]),conditional=None)
        if seen and seen['findings']:
            warnings.append('first branch · '+' / '.join(seen['findings']))
        if status=='accepted' and seen['label'] in OPEN:
            # The segment stays available. It is an estimate only if it is the first branch.
            status = 'conditional'
            c = cells[proposal]
            extra['conditional'] = dict(index=proposal,segment_MPa=c['E_MPa'],
                yield_MPa=c['yield_MPa'],rows=c['rows'],assumes='segment is the first elastic branch',
                unknown_modulus=unknown(points,seen['initial_at_least_MPa'],delta))
    shown = proposal if proposal is not None else legacy
    if shown is not None and not 1000<cells[shown]['E_MPa']<1e6:
        warnings.append('check metal modulus units')
    auto = proposal if status=='accepted' else None
    return dict(lows=lows,highs=highs,delta=delta,auto=auto,
                status=status,proposal=proposal,score_only=legacy,
                valid_count=len(valid),eligible_count=len(eligible),
                stiffness=evidence,reasons=reasons,cells=cells,warnings=warnings,log=log,**extra)
