import json, sys, statistics as st
d = json.load(open(sys.argv[1]))
M = d['mins']; n = len(M)
g = lambda k, i: (d[k][i] if i < len(d[k]) else None)
print('levels', d['ctx']['levels'], 'vp', json.dumps(d['ctx'].get('vp'))[:300], 'cpr', d['ctx'].get('cpr'))
# first-15
f15h = max(x for x in d['fhi'][:15] if x); f15l = min(x for x in d['flo'][:15] if x)
print('first15', f15h, f15l)
# 15-min candles
for s in range(0, n, 15):
    hi = max(x for x in d['fhi'][s:s+15] if x); lo = min(x for x in d['flo'][s:s+15] if x)
    c = [x for x in d['fut'][s:s+15] if x][-1]
    print('15m', M[s], 'H', hi, 'L', lo, 'C', c, 'beyond f15', 'ABOVE' if lo > f15h else 'BELOW' if hi < f15l else '')
# 3-min closes vs vwap
prev = None
for s in range(0, n - 2, 3):
    c = d['fut'][s+2]; v = d['vwap'][s+2]
    if c is None or v is None: continue
    side = 'above' if c > v else 'below'
    if prev and side != prev: print('VWAP 3m close', M[s+2], side, c, round(v,1))
    prev = side
# delta vs running normal
D = d['delta']; OI = d['oi']
print('--- big delta minutes (>=3x running median |delta|) / oi change')
for i in range(len(D)):
    if D[i] is None or i < 10: continue
    base = st.median([abs(x) for x in D[:i] if x is not None]) or 1
    doi = (OI[i] - OI[i-1]) if i < len(OI) and OI[i] and OI[i-1] else None
    pr = (d['fut'][i] - d['fut'][i-1]) if d['fut'][i] and d['fut'][i-1] else None
    if abs(D[i]) >= 3 * base:
        print(M[i], 'delta', D[i], 'x%.1f' % (abs(D[i]) / base), 'oi', doi, 'px', pr, 'hi', d['fhi'][i], 'lo', d['flo'][i], 'c', d['fut'][i])
print('--- big OI minutes')
dois = [(OI[i] - OI[i-1]) for i in range(1, len(OI)) if OI[i] and OI[i-1]]
med = st.median([abs(x) for x in dois])
for i in range(1, len(OI)):
    if OI[i] and OI[i-1] and abs(OI[i]-OI[i-1]) >= 4 * med:
        print(M[i], 'oi', OI[i]-OI[i-1], 'x%.1f' % (abs(OI[i]-OI[i-1]) / med), 'delta', D[i] if i < len(D) else None, 'c', d['fut'][i])
print('--- pushes')
for p in d['pushes']:
    print(p['t'], p['dir'], p['lots'], 'norm', p['norm'], p['k'], p['side'], 'ans', p['ans'], p['chg'], 'held', p.get('held'), 'who', p.get('who'), 'behind', p.get('behind'))
print('--- fights')
for f in d['fights']:
    print(f['k'], f['side'], f['born'], f['stamps'], f.get('ending'))
print('--- runs'); [print(r) for r in d['runs']]
print('--- sides')
pw = None
for x in d['sides']:
    if x.get('word') != pw: print(x); pw = x.get('word')
print('--- mstate word changes')
pw = None
for x in d['mstate']:
    w = (x.get('word'), x.get('dir'))
    if w != pw: print(x['t'], x.get('word'), x.get('dir'), (x.get('why') or '')[:120]); pw = w
