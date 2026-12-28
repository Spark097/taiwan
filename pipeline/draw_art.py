# 画地图标志的立体小插画（SVG，透明底）。用法：python -I pipeline/draw_art.py [输出目录]
import os,random,sys
OUT=sys.argv[1] if len(sys.argv)>1 else os.path.join(os.path.dirname(os.path.abspath(__file__)),'../web/art'); C=.866; INK='#1b1f27'
def shade(c,f):
    r=[int(c[i:i+2],16) for i in (1,3,5)]
    r=[min(255,max(0,round(v*f if f<1 else v+(255-v)*(f-1)))) for v in r]; return '#%02x%02x%02x'%tuple(r)
class A:
    def __init__(s,base=150,cx=128): s.o=[];s.b=base;s.cx=cx
    def p(s,x,y,z=0): return (round(s.cx+(x-y)*C,1),round(s.b+(x+y)*.5-z,1))
    def poly(s,pts,fill,st=INK,w=1.2,extra=''): s.o.append(f'<path d="M{" L".join("%s %s"%q for q in pts)}Z" fill="{fill}" stroke="{st}" stroke-width="{w}" {extra}/>')
    def raw(s,t): s.o.append(t)
    def quad(s,f,fill,st='none',w=0): s.poly([s.p(*q) for q in f],fill,st,w)
    # 左面 y=Y（u 沿 x），右面 x=X（u 沿 y）
    def L(s,Y,x0,x1,z0,z1,fill,**k): s.quad([(x0,Y,z0),(x1,Y,z0),(x1,Y,z1),(x0,Y,z1)],fill,**k)
    def R(s,X,y0,y1,z0,z1,fill,**k): s.quad([(X,y0,z0),(X,y1,z0),(X,y1,z1),(X,y0,z1)],fill,**k)
    def T(s,x0,x1,y0,y1,z,fill,**k): s.quad([(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],fill,**k)
    def fr(s,cx,cy,z0,z1,a0,b0,a1,b1,c,top=None,w=1.2):
        s.quad([(cx-a0,cy+b0,z0),(cx+a0,cy+b0,z0),(cx+a1,cy+b1,z1),(cx-a1,cy+b1,z1)],c,INK,w)
        s.quad([(cx+a0,cy-b0,z0),(cx+a0,cy+b0,z0),(cx+a1,cy+b1,z1),(cx+a1,cy-b1,z1)],shade(c,.68),INK,w)
        s.quad([(cx-a1,cy-b1,z1),(cx+a1,cy-b1,z1),(cx+a1,cy+b1,z1),(cx-a1,cy+b1,z1)],top or shade(c,1.35),INK,w)
    def box(s,x0,x1,y0,y1,z0,z1,c,top=None,w=1.2): s.fr((x0+x1)/2,(y0+y1)/2,z0,z1,(x1-x0)/2,(y1-y0)/2,(x1-x0)/2,(y1-y0)/2,c,top,w)
    def shadow(s,x0,x1,y0,y1): s.quad([(x0+14,y0-10,0),(x1+22,y0-10,0),(x1+22,y1,0),(x0+14,y1,0)],'#0006')
    def tree(s,x,y,r=7,c='#4c9a45'):
        X,Y=s.p(x,y); s.raw(f'<rect x="{X-1.3}" y="{Y-r}" width="2.6" height="{r}" fill="#6b4a2f"/><circle cx="{X}" cy="{Y-r*1.7}" r="{r}" fill="{c}" stroke="{INK}" stroke-width="1"/><circle cx="{X-r*.3}" cy="{Y-r*2}" r="{r*.5}" fill="{shade(c,1.3)}"/>')
    def save(s,n,k=1): open(f'{OUT}/{n}.svg','w').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" stroke-linejoin="round" stroke-linecap="round">'+f'<g transform="translate({128-128*k:.1f} {128-128*k:.1f}) scale({k})">'+''.join(s.o)+'</g></svg>')

# ---- 台北 101 ----
a=A(200); a.shadow(-34,34,-34,34)
a.box(-44,44,-44,44,0,3,'#b9b7ae')
a.box(-38,2,-38,38,3,20,'#8fa9a6')
g='#3f9c93'
a.fr(0,0,3,50,21,21,16.5,16.5,g)
for i in range(1,8):
    z=3+i*6; k=21-4.5*i/8; a.L(k,-k,k,z,z+1,'#bdeae0'); a.R(k,-k,k,z,z+1,'#6fb8ad')
z=50
for i in range(8):
    a.fr(0,0,z,z+13.5,13.2,13.2,17.4,17.4,g,'#8fd6ca')
    for f in(.25,.5,.75):
        k=13.2+4.2*f; q=z+13.5*f
        a.L(k,-k,k,q,q+1,'#c4efe6'); a.R(k,-k,k,q,q+1,'#5fa89e')
    for u in(-6,0,6): a.quad([(u,13.4,z),(u+.9,13.4,z),(u+1.2,17.4,z+13.5),(u,17.4,z+13.5)],'#2d7b74')
    a.L(15.2,-3,3,z+4,z+9,'#e8c25a',st=INK,w=.6); a.R(15.2,-3,3,z+4,z+9,'#b8923a',st=INK,w=.6)
    z+=13.5
a.fr(0,0,z,z+7,11,11,9,9,g); a.fr(0,0,z+7,z+13,6.5,6.5,8,8,g); a.fr(0,0,z+13,z+18,4,4,3,3,'#9fc9c2')
a.box(-1.1,1.1,-1.1,1.1,z+18,z+34,'#dfe6e6',w=.8)
for t in((46,20,7),(46,-20,6),(-16,52,6),(20,50,7)): a.tree(*t)
a.save('taipei-101')

# ---- 总统府 ----
a=A(150); br='#b5483a'; wh='#f3e6d2'
a.quad([(-92,-46,0),(92,-46,0),(92,66,0),(-92,66,0)],'#7fae66',INK,1.2); a.T(-92,92,46,58,0,'#8d8f94'); a.T(-12,12,30,46,0,'#cfc6b2')
def wing(x0,x1,y0,y1,h,n,m,rows=3):
    a.box(x0,x1,y0,y1,0,h,br,'#8f9a90')
    for r in range(rows):
        z=h*(r+.95)/rows-1.5; a.L(y1,x0,x1,z,z+2,wh); a.R(x1,y0,y1,z,z+2,shade(wh,.72))
        lo=h*r/rows+2.5; hi=lo+h/rows*.55
        for i in range(n):
            u=x0+(x1-x0)*(i+.5)/n; w=(x1-x0)/n*.28; a.L(y1,u-w-1,u+w+1,lo-.6,hi+1,wh); a.L(y1,u-w,u+w,lo,hi,'#2e3a48')
        for i in range(m):
            u=y0+(y1-y0)*(i+.5)/m; w=(y1-y0)/m*.28; a.R(x1,u-w-1,u+w+1,lo-.6,hi+1,shade(wh,.72)); a.R(x1,u-w,u+w,lo,hi,'#1d2632')
wing(-80,80,-34,26,30,16,6)
a.T(-66,-10,-24,14,30.2,'#5d6a5c'); a.T(10,66,-24,14,30.2,'#5d6a5c')
def turret(cx,cy,r,h):
    wing(cx-r,cx+r,cy-r,cy+r,h,2,2,4); a.box(cx-r-1.5,cx+r+1.5,cy-r-1.5,cy+r+1.5,h,h+3,wh); a.fr(cx,cy,h+3,h+13,r*.8,r*.8,1,1,'#5f8f7d')
turret(-72,20,9,38)
# 中央高塔
wing(-11,11,-6,16,86,3,3,8)
a.box(-13,13,-8,18,86,90,wh); wing_=a.box(-8,8,-3,13,90,102,br); 
for u in(-4,4): a.L(13,u-2,u+2,92,99,'#2e3a48'); a.R(8,u+3,u+7,92,99,'#1d2632')
a.box(-9.5,9.5,-4.5,14.5,102,105,wh); a.fr(0,5,105,114,7,7,1.2,1.2,'#5f8f7d')
X,Y=a.p(0,5,114); a.raw(f'<path d="M{X} {Y}V{Y-20}" stroke="{INK}" stroke-width="1.6"/><path d="M{X} {Y-20}h17v11h-17z" fill="#d8232f" stroke="{INK}" stroke-width=".8"/><path d="M{X} {Y-20}h8.5v5.5h-8.5z" fill="#1d3f94"/><circle cx="{X+4.2}" cy="{Y-17.2}" r="1.6" fill="#fff"/>')
wing(-20,20,24,34,32,5,2); a.box(-21.5,21.5,23,35.5,32,35,wh); a.box(-10,10,34,42,0,14,wh); a.L(42,-6,-1,0,10,'#2e3a48'); a.L(42,1,6,0,10,'#2e3a48')
turret(72,20,9,38)
for x in(-80,-62,-44,-28,28,44,62,80): a.tree(x,62,5.5)
a.save('presidential-office',.92)

# ---- 大甲镇澜宫 ----
a=A(158); 
a.quad([(-74,-46,0),(74,-46,0),(74,66,0),(-74,66,0)],'#c9b99a',INK,1.2)
for i in range(-60,74,16): a.quad([(i,-46,0),(i+.8,-46,0),(i+.8,66,0),(i,66,0)],'#ab9a7b')
a.box(-62,62,-34,30,0,6,'#d9d3c6')
a.box(-56,56,-28,16,6,40,'#a8372c')
for u in(-36,0,36):
    a.L(16,u-8,u+8,6,32,'#3a1712',st='#e0b04a',w=1.4); a.L(16,u-.5,u+.5,6,32,'#e0b04a')
for u in(-18,18): a.L(16,u-6,u+6,12,30,'#2f6f66',st='#e0b04a',w=1.2)
a.R(56,-20,8,14,30,'#6f8f86',st='#caa04a',w=1.2)
def roof(x0,x1,y0,y1,z,h,up,c='#e08a2e'):
    ym=(y0+y1)/2; e=6
    def cur(xa,xb,y,z0,u,n=16): # 两端翘起的弧线
        return [a.p(xa+(xb-xa)*i/n,y,z0+u*abs(2*i/n-1)**3) for i in range(n+1)]
    ea=cur(x0,x1,y1,z,up*.6); ri=cur(x0+e,x1-e,ym,z+h,up)
    a.poly([a.p(x1-e-2,y0+4,z+1),a.p(x1-e-2,y1-4,z+1),a.p(x1-e-2,ym,z+h-1)],'#8f2f26')
    a.poly(ea+ri[::-1],c)
    for i in range(1,24):
        f=i/24; q=lambda L:(L[min(15,int(f*16))],L[min(15,int(f*16))+1],f*16-min(15,int(f*16)))
        (p,r,t),(s,v,w)=q(ea),q(ri); a.raw(f'<path d="M{p[0]+(r[0]-p[0])*t:.1f} {p[1]+(r[1]-p[1])*t:.1f}L{s[0]+(v[0]-s[0])*w:.1f} {s[1]+(v[1]-s[1])*w:.1f}" stroke="{shade(c,.72)}" stroke-width="1.1"/>')
    d=' L'.join('%s %s'%q for q in ea); a.raw(f'<path d="M{d}" fill="none" stroke="#2f7d6b" stroke-width="3"/>')
    ends=cur(x0-1,x1+1,ym,z+h+1,up*1.5); d=' L'.join('%s %s'%q for q in ends)
    a.raw(f'<path d="M{d}" fill="none" stroke="{INK}" stroke-width="7"/><path d="M{d}" fill="none" stroke="#d6453a" stroke-width="4.8"/><path d="M{d}" fill="none" stroke="#f3cf6b" stroke-width="1.6"/>')
    return ym,z+h
for u in(-54,-26,-10,10,26,54):
    a.box(u-2,u+2,24,28,6,37,'#c94335',w=.9) # 柱
roof(-66,66,-36,30,38,17,9)
a.box(-34,34,-18,8,50,66,'#a8372c'); 
for u in(-22,-8,8,22): a.L(8,u-4.5,u+4.5,55,63,'#2f6f66',st='#e0b04a',w=1)
ym,zt=roof(-44,44,-28,20,64,19,11)
def dragon(x,s,z):
    X,Y=a.p(x,ym,z); a.raw(f'<g transform="translate({X} {Y}) skewY({30 if s>0 else 30}) scale({s} 1)"><path d="M-15 0C-13-10-7-2-4-7S2-15 6-9" fill="none" stroke="{INK}" stroke-width="6"/><path d="M-15 0C-13-10-7-2-4-7S2-15 6-9" fill="none" stroke="#35a27f" stroke-width="3.8"/><circle cx="7" cy="-8" r="3.4" fill="#f3cf6b" stroke="{INK}" stroke-width="1"/></g>')
dragon(-17,1,zt+5); dragon(17,-1,zt+5)
X,Y=a.p(0,ym,zt+5); a.raw(f'<circle cx="{X}" cy="{Y-9}" r="4.6" fill="#ff5a3c" stroke="{INK}" stroke-width="1.2"/><circle cx="{X-1.2}" cy="{Y-10.2}" r="1.5" fill="#ffd9a0"/>')
for u in(-40,-18,18,40):
    X,Y=a.p(u,30,34); a.raw(f'<path d="M{X} {Y-4}v4" stroke="{INK}"/><ellipse cx="{X}" cy="{Y+4}" rx="4.6" ry="5.2" fill="#ff4b33" stroke="{INK}" stroke-width="1"/><path d="M{X-2} {Y+9}h4v3h-4z" fill="#f3cf6b"/>')
# 妈祖神轿
a.box(8,60,49,51,7,9,'#7a4a22',w=.8); a.box(24,42,41,57,4,22,'#d8322b'); a.L(57,27,39,8,18,'#f3cf6b',st=INK,w=.8); a.R(42,44,54,8,18,'#b98a2e',st=INK,w=.8); a.fr(33,49,22,31,12,11,3,3,'#f0b93a'); X,Y=a.p(33,49,31); a.raw(f'<circle cx="{X}" cy="{Y-2}" r="3" fill="#ff5a3c" stroke="{INK}"/>')
a.box(-34,-18,42,54,0,9,'#b98a2e'); X,Y=a.p(-26,48,11); a.raw(f'<path d="M{X} {Y}c-5-9 6-12 0-22" fill="none" stroke="#fff" stroke-opacity=".75" stroke-width="3"/>')
a.save('zhenlan-temple')

# ---- 玉山 ----
a=A(); P=a.poly
a.raw('<ellipse cx="132" cy="206" rx="112" ry="30" fill="#0005"/>')
def m(pts,c): P(pts,c,INK,1.1)
# 后山
m([(20,196),(66,104),(92,150),(80,204)],'#7f93a8'); m([(66,104),(112,190),(80,204),(80,150)],'#5a6c82')
P([(66,104),(52,132),(62,128),(68,138),(76,128),(82,134)],'#f4f8fc')
m([(160,200),(196,92),(204,150),(200,206)],'#7f93a8'); m([(196,92),(240,196),(200,206),(204,150)],'#4f6076')
P([(196,92),(185,125),(194,120),(200,132),(207,121),(211,128)],'#f4f8fc')
# 主峰
m([(34,204),(128,24),(120,96),(104,150),(110,214)],'#93a5b6'); m([(128,24),(226,204),(110,214),(104,150),(120,96)],'#56687f')
m([(78,120),(98,82),(92,142),(70,190),(52,170)],'#a9b9c7'); m([(128,24),(150,64),(142,112),(158,150),(140,212),(110,214),(104,150),(120,96)],'#6d8096')
m([(158,150),(178,116),(200,157),(182,208),(140,212)],'#48586d')
P([(128,24),(94,89),(104,84),(108,98),(116,88),(120,104),(127,88),(134,106),(143,86),(150,98),(158,80)],'#fdfeff'); P([(128,24),(120,98),(127,88),(134,106),(143,86),(150,98),(158,80)],'#cddcea','none',0)
# 林带
random.seed(4)
P([(22,204),(44,176),(66,188),(88,170),(112,186),(138,172),(164,188),(190,172),(214,186),(238,204),(206,224),(130,232),(54,224)],'#3f7d45')
P([(22,204),(60,200),(110,212),(160,204),(238,204),(206,224),(130,232),(54,224)],'#58a052','none',0)
for i,(x,y) in enumerate(sorted([(random.uniform(38,222),random.uniform(188,224)) for _ in range(46)],key=lambda q:q[1])):
    if abs(x-130)/108+max(0,y-200)/42>1.05: continue
    c=['#2f6b3a','#3b8046','#276035'][i%3]; a.raw(f'<path d="M{x:.0f} {y-18:.0f}l6 11h-3l4 8h-14l4-8h-3z" fill="{c}" stroke="{INK}" stroke-width=".9"/>')
X=128;a.raw(f'<path d="M{X} 25V8" stroke="{INK}" stroke-width="1.8"/><path d="M{X} 8l13 4-13 5z" fill="#ffc53d" stroke="{INK}" stroke-width="1"/>')
a.save('yushan')

# ---- 核电厂 ----
a=A(156)
a.quad([(-78,-62,0),(80,-62,0),(80,70,0),(-78,70,0)],'#8fb274',INK,1.2)
a.quad([(-78,44,0),(80,44,0),(80,70,0),(-78,70,0)],'#3d95c9'); a.quad([(-78,42,0),(80,42,0),(80,46,0),(-78,46,0)],'#d9d3c6')
for x in range(-66,70,26): a.quad([(x,56,0),(x+12,56,0),(x+12,57.4,0),(x,57.4,0)],'#a9dcf5')
a.T(-70,74,-54,38,0,'#b7bab8')
def cyl(x,y,r,z0,z1,c,dome=0,bands=()):
    X,Y=a.p(x,y); rx=r*1.22; ry=r*.7; i=f'g{len(a.o)}'
    a.raw(f'<defs><linearGradient id="{i}"><stop offset="0" stop-color="{shade(c,1.2)}"/><stop offset=".45" stop-color="{c}"/><stop offset="1" stop-color="{shade(c,.6)}"/></linearGradient></defs>')
    top=f'A{rx} {dome} 0 0 1 {X+rx} {Y-z1}' if dome else f'A{rx} {ry} 0 0 1 {X+rx} {Y-z1}'
    a.raw(f'<path d="M{X-rx} {Y-z0}V{Y-z1}{top}V{Y-z0}A{rx} {ry} 0 0 1 {X-rx} {Y-z0}Z" fill="url(#{i})" stroke="{INK}" stroke-width="1.3"/>')
    for p,q,k in bands: a.raw(f'<path d="M{X-rx} {Y-p}V{Y-q}A{rx} {ry} 0 0 0 {X+rx} {Y-q}V{Y-p}A{rx} {ry} 0 0 1 {X-rx} {Y-p}Z" fill="{k}"/>')
    if not dome: a.raw(f'<ellipse cx="{X}" cy="{Y-z1}" rx="{rx}" ry="{ry}" fill="{shade(c,.5)}" stroke="{INK}" stroke-width="1"/>')
cyl(-54,-40,4.5,0,100,'#f1efe9',bands=[(z,z+13,'#d8453a') for z in(46,66,86)])
def unit(x):
    a.box(x-28,x+4,-46,-14,0,30,'#cfd6d8')
    cyl(x+4,-16,21,0,56,'#e9e4d6',dome=24,bands=[(50,53,'#e08a2e')])
    X,Y=a.p(x+4,-16); a.raw(f'<path d="M{X-14} {Y-68}q5-8 13-9" fill="none" stroke="#fff" stroke-width="3" stroke-opacity=".8"/>')
unit(-20); unit(48)
a.box(-66,66,10,32,0,24,'#5f9fc0','#dfe8ec')
for u in range(-60,64,12): a.L(32,u,u+7,12,18,'#dff3ff')
for z in(4,): a.L(32,-66,66,z,z+2,'#d8e6ec')
for u in(16,24): a.R(66,u-2.5,u+2.5,10,17,'#9cc7dc')
X,Y=a.p(0,33,0); 
for t in((-74,30,5),(-74,14,5),(76,24,5),(76,8,5)): a.tree(*t)
a.save('nuclear',.96)
