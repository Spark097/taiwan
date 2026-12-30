# 画格子画面（树林、山、农田、村镇、城市），每张正好铺在一个六边形格子里。
# 用法：python -I pipeline/draw_cells.py   → web/packs/taiwan/art/cell/*.svg
import math, random, pathlib
OUT = pathlib.Path(__file__).resolve().parent.parent / 'web/packs/taiwan/art/cell'; INK = '#1f2a1c'
# 台湾一带 H3 res 7 格子的实际形状：各顶点的方位角和半径（米）；画布 256 = 2900 米，四周各留 32 给高出格子的部分
HEX = [(128 + r*256/2900*math.cos(math.radians(t)), 128 - r*256/2900*math.sin(math.radians(t))) for t, r in ((-25,1340),(39,1258),(100,1370),(155,1340),(219,1258),(280,1370))]
HP = 'M' + 'L'.join('%.1f %.1f' % p for p in HEX) + 'Z'

def shade(c, f):
    r = [int(c[i:i+2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(min(255, max(0, round(v*f if f < 1 else v + (255-v)*(f-1)))) for v in r)
def inside(x, y, k=.86):
    q = [(128+(a-128)*k, 128+(b-128)*k) for a, b in HEX]
    s = [(b[0]-a[0])*(y-a[1]) - (b[1]-a[1])*(x-a[0]) for a, b in zip(q, q[1:]+q[:1])]
    return all(v <= 0 for v in s) or all(v >= 0 for v in s)
def scatter(n, gap, k=.86, avoid=()):
    pts = []
    for _ in range(6000):
        x, y = random.uniform(8, 248), random.uniform(8, 248)
        if inside(x, y, k) and all(math.hypot(x-a, (y-b)*1.25) > gap for a, b in pts) and all(math.hypot(x-a, y-b) > r for a, b, r in avoid): pts.append((x, y))
        if len(pts) == n: break
    return pts
def path(d, fill='none', st=INK, w=1.2, x=''): return f'<path d="{d}" fill="{fill}" stroke="{st}" stroke-width="{w}" {x}/>'
def save(name, parts): (OUT/f'{name}.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-32 -32 320 320" width="320" height="320" stroke-linejoin="round" stroke-linecap="round">' + f'<defs><clipPath id="h"><path d="{HP}"/></clipPath></defs>' + ''.join(parts) + '</svg>')
def blob(x, y, r, c): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{c}"/>'
def tree(x, y, r):
    c = random.choice(['#4f8f35', '#5a9a3a', '#457f30', '#4f8f35', '#8f9a3a'])
    return (f'<ellipse cx="{x+r*.35:.1f}" cy="{y+1:.1f}" rx="{r*1.05:.1f}" ry="{r*.4:.1f}" fill="#0004"/>' + path(f'M{x:.1f} {y:.1f}v{-r*.9:.1f}', st='#5a3f26', w=r*.28)
        + f'<circle cx="{x:.1f}" cy="{y-r*1.5:.1f}" r="{r:.1f}" fill="{shade(c,.72)}" stroke="{INK}" stroke-width="1.1"/>' + blob(x-r*.12, y-r*1.65, r*.78, c) + blob(x-r*.32, y-r*1.95, r*.42, shade(c, 1.28)))
def pine(x, y, h):
    c = random.choice(['#2f6b43', '#37784a', '#28603b']); w = h*.36
    return f'<ellipse cx="{x+w*.4:.1f}" cy="{y:.1f}" rx="{w:.1f}" ry="{w*.35:.1f}" fill="#0004"/>' + path(f'M{x:.1f} {y-h:.1f}l{w*.62:.1f} {h*.42:.1f}h{-w*.24:.1f}l{w*.62:.1f} {h*.5:.1f}h{-2*w:.1f}l{w*.62:.1f} {-h*.5:.1f}h{-w*.24:.1f}Z', c, w=1) + path(f'M{x:.1f} {y-h:.1f}l{-w*.62:.1f} {h*.42:.1f}h{w*.24:.1f}l{-w*.62:.1f} {h*.5:.1f}h{w*.9:.1f}Z', shade(c, 1.2), 'none', 0)
def box(x, y, w, d, h, c, roof=None, win=0, gable=0):   # x,y 是底面中心，斜 45° 视角
    P = lambda a, b, z=0: (x+(a-b)*.866, y+(a+b)*.5-z); L = lambda q: 'M'+'L'.join('%.1f %.1f' % p for p in q)+'Z'; w /= 2; d /= 2
    o = path(L([P(-w,d),P(w,d),P(w,d,h),P(-w,d,h)]), c, w=.9) + path(L([P(w,-d),P(w,d),P(w,d,h),P(w,-d,h)]), shade(c, .68), w=.9)
    if win:
        n = max(2, int(h/win))
        for i in range(n):
            z = h*(i+.45)/n; o += path('M%.1f %.1fL%.1f %.1f' % (*P(-w*.76,d,z), *P(w*.76,d,z)), st='#2f4254', w=min(2, win*.36), x='stroke-dasharray="1.7 1.5" stroke-linecap="butt"') + path('M%.1f %.1fL%.1f %.1f' % (*P(w,d*.76,z), *P(w,-d*.76,z)), st='#1f2d3a', w=min(2, win*.36), x='stroke-dasharray="1.7 1.5" stroke-linecap="butt"')
    r = roof or shade(c, 1.3)
    if not gable: return o + path(L([P(-w,-d,h),P(w,-d,h),P(w,d,h),P(-w,d,h)]), r, w=.9)
    return o + path(L([P(w,-d,h),P(w,d,h),P(w,0,h+gable)]), shade(c, .68), w=.9) + path(L([P(-w,-d,h),P(w,-d,h),P(w,0,h+gable),P(-w,0,h+gable)]), shade(r, .75), w=.9) + path(L([P(-w-1,d+1,h-1),P(w+1,d+1,h-1),P(w+1,0,h+gable),P(-w-1,0,h+gable)]), r, w=.9)
def bydepth(items): return [s for _, s in sorted(items, key=lambda t: t[0])]
HOUSE = ['#efe3cc', '#e2d2b4', '#d9dcd8', '#f3ece0']; ROOF = ['#b5533a', '#c4684a', '#8a4a3c', '#5f7f94', '#7d8790']
def house(x, y, s=1): return box(x, y, 13*s, 10*s, 7*s, random.choice(HOUSE), random.choice(ROOF), gable=5*s)
def fields(cols, skip=()):   # 田块：整格铺满，沿格子边裁齐
    o = [f'<g clip-path="url(#h)">']; ax, ay, bx, by = 46, 14, -17, 40
    for i in range(-5, 6):
        for j in range(-5, 6):
            x, y = 128+i*ax+j*bx+random.uniform(-3, 3), 128+i*ay+j*by; c = random.choice(cols); q = [(x, y), (x+ax, y+ay), (x+ax+bx, y+ay+by), (x+bx, y+by)]
            if random.random() < .3: q = [(x, y), (x+ax/2, y+ay/2), (x+ax/2+bx, y+ay/2+by), (x+bx, y+by)]; o.append(path('M'+'L'.join('%.1f %.1f' % (a+ax/2, b+ay/2) for a, b in q)+'Z', random.choice(cols), '#66803f', 1.6))
            o.append(path('M'+'L'.join('%.1f %.1f' % p for p in q)+'Z', c, '#66803f', 1.6))
            for t in (.14, .28, .42, .56, .7, .84): o.append(path('M%.1f %.1fL%.1f %.1f' % (q[0][0]+(q[3][0]-q[0][0])*t, q[0][1]+(q[3][1]-q[0][1])*t, q[1][0]+(q[2][0]-q[1][0])*t, q[1][1]+(q[2][1]-q[1][1])*t), st=shade(c, .84), w=1.4))
    return o + ['</g>']
RICE = ['#a9c95a', '#8fbb4e', '#c9cf62', '#7faa48', '#d9c25a', '#9cc257', '#b48f5a']

for i in (1, 2, 3):   # 阔叶林：低山丘陵
    random.seed(10+i); save(f'forest-{i}', bydepth([(y, tree(x, y, random.uniform(12, 16.5))) for x, y in scatter(24, 25, .88)]))
for i in (1, 2, 3):   # 针叶林山地：1000 米以上
    random.seed(20+i); it = []
    for x, y in scatter(3, 74, .5): 
        h, w = random.uniform(56, 74), random.uniform(44, 54); c = '#6f9560'
        it.append((y, path(f'M{x-w:.0f} {y+10:.0f}Q{x-w*.45:.0f} {y-h*.55:.0f} {x-6:.0f} {y-h:.0f}Q{x+w*.4:.0f} {y-h*.6:.0f} {x+w:.0f} {y+10:.0f}Q{x:.0f} {y+24:.0f} {x-w:.0f} {y+10:.0f}Z', c) + path(f'M{x-6:.0f} {y-h:.0f}Q{x+w*.4:.0f} {y-h*.6:.0f} {x+w:.0f} {y+10:.0f}Q{x+w*.5:.0f} {y+18:.0f} {x+8:.0f} {y+17:.0f}Q{x+14:.0f} {y-h*.4:.0f} {x-6:.0f} {y-h:.0f}Z', shade(c, .74), 'none', 0)))
    it += [(y, pine(x, y, random.uniform(24, 33))) for x, y in scatter(24, 24, .9)]; save(f'ridge-{i}', bydepth(it))
for i in (1, 2, 3):   # 高山：2500 米以上
    random.seed(33+i); it = []
    for n, (x, y) in enumerate(sorted(scatter(3, 66, .5), key=lambda p: p[1])):
        h, w = random.uniform(88, 112), random.uniform(48, 60); y += 14; t = x+random.uniform(-8, 8); f = lambda a, b: f'{t+(x+a*w-t)*b:.0f} {y-h+h*b:.0f}'
        it.append((y, path(f'M{x-w:.0f} {y:.0f}L{f(-.9,.55)}L{t:.0f} {y-h:.0f}L{f(.8,.5)}L{x+w:.0f} {y:.0f}Q{x:.0f} {y+18:.0f} {x-w:.0f} {y:.0f}Z', '#9aa8b0') + path(f'M{t:.0f} {y-h:.0f}L{f(.8,.5)}L{x+w:.0f} {y:.0f}Q{x+w*.5:.0f} {y+12:.0f} {x+6:.0f} {y+12:.0f}L{x+12:.0f} {y-h*.4:.0f}Z', '#68777f', 'none', 0)
            + path(f'M{t:.0f} {y-h:.0f}L{f(-.86,.36)}L{f(-.4,.3)}L{f(-.12,.42)}L{f(.2,.3)}L{f(.5,.42)}L{f(.82,.33)}Z', '#f6fafc', w=1)))
    it += [(y, pine(x, y, random.uniform(17, 23))) for x, y in scatter(30, 19, .92) if y > 120]; save(f'peak-{i}', bydepth(it))
for i in (1, 2, 3):   # 农田
    random.seed(40+i); f = fields(RICE); it = [(y, tree(x, y, 8)) for x, y in scatter(5, 60, .8)]
    x, y = scatter(1, 1, .5)[0]; it += [(y, house(x, y, 1.25)), (y+2, tree(x+20, y+5, 8))]; save(f'field-{i}', f + bydepth(it))
def low(x, y): return box(x, y, 15, 13, random.uniform(9, 19), random.choice(HOUSE+['#d9b9a0', '#c9c4b8']), random.choice(['#c8644a', '#9aa39c', '#b9c0bd', '#5f94a0', '#d8d2c2']), 6)
def high(x, y):
    t = max(0, 1-math.hypot(x-128, y-128)/105); h = random.uniform(13, 24)+t*random.uniform(10, 58); return box(x, y, 16, 14, h, random.choice(['#e4dccb', '#cfd6da', '#b98a6c', '#8fb0c4', '#d9c3a4', '#a9b4ba', '#c47a5c', '#6f9fbe']), None, 6.5)
def ground(c, parks=0):   # 街区地面：道路加几块公园
    o = [f'<g clip-path="url(#h)"><path d="{HP}" fill="{c}"/>'] + [path(f'M{-60+i*42} 250L{200+i*42} 100M{-60+i*42} 0L{220+i*42} 162', st='#e9e4d6', w=4) for i in range(-3, 6)]
    spots = scatter(parks, 78, .62)
    return o + [path(f'M{x-34:.0f} {y:.0f}L{x:.0f} {y-20:.0f}L{x+34:.0f} {y:.0f}L{x:.0f} {y+20:.0f}Z', '#86b85c', '#5f8a45', 1.4) for x, y in spots] + ['</g>'], [(x, y, 31) for x, y in spots]
def settle(name, seed, n, gap, draw, k, base, trees, parks=0):   # 房子聚在中间，外围留给田或树
    random.seed(seed); f, green = ground(base, parks) if isinstance(base, str) else (fields(RICE) if base else [], [])
    pts = scatter(n, gap, k, green); avoid = [(a, b, 15) for a, b in pts]
    it = [(y, draw(x, y)) for x, y in pts] + [(y, tree(x, y, 8 if base else 12)) for x, y in scatter(trees, 24 if base else 27, .88, avoid)]
    it += [(y+dy, tree(x+dx, y+dy, 8)) for x, y, _ in green for dx, dy in ((-15, 0), (2, -7), (15, 2), (0, 9))]
    save(name, f + bydepth(it))
house_ = lambda x, y: house(x, y, random.uniform(1.05, 1.3))
for i in (1, 2, 3):   # 每格约 5 平方公里；人数分级见 web/index.html 的 sceneOf()
    settle(f'village-{i}', 50+i, 9, 20, house_, .36, True, 6)
    settle(f'suburb-{i}', 90+i, 24, 19, low, .5, True, 7)
    settle(f'town-{i}', 70+i, 44, 21, low, .84, '#a4c078', 18, 1)
    settle(f'city-{i}', 80+i, 62, 20, high, .9, '#a6ad94', 8, 2)
    settle(f'hamlet-{i}', 60+i, 6, 22, house_, .3, False, 17)
    settle(f'valley-{i}', 100+i, 22, 19, low, .46, False, 14)
