# 画地图标志的立体小插画（SVG，透明底）。用法：python -I pipeline/draw_art.py [输出目录]
import math,os,random,sys
OUT=sys.argv[1] if len(sys.argv)>1 else os.path.join(os.path.dirname(os.path.abspath(__file__)),'../web/packs/taiwan/art'); C=.866; INK='#1b1f27'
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
    def save(s,n,k=1,dy=0): open(f'{OUT}/{n}.svg','w').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256" stroke-linejoin="round" stroke-linecap="round">'+f'<g transform="translate({128-128*k:.1f} {128-128*k+dy:.1f}) scale({k})">'+''.join(s.o)+'</g></svg>')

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

# ======== 共用零件 ========
GOLD='#f3cf6b'
def ground(c='#8fb878',x0=-74,x1=74,y0=-60,y1=66,h=4,side='#8a7a5c'):
    a.quad([(x0,y1,-h),(x1,y1,-h),(x1,y1,0),(x0,y1,0)],side,INK,1.1); a.quad([(x1,y0,-h),(x1,y1,-h),(x1,y1,0),(x1,y0,0)],shade(side,.7),INK,1.1); a.T(x0,x1,y0,y1,0,c,st=INK,w=1.1)
def win(Y,x0,x1,z0,z1,n,c='#2e3a48',f=.55,st='none',w=0,arch=0):
    d=(x1-x0)/n
    for i in range(n):
        u=x0+d*(i+.5); q=[(u-d*f/2,Y,z0),(u+d*f/2,Y,z0),(u+d*f/2,Y,z1)]+([(u,Y,z1+d*f*.5)] if arch else [])+[(u-d*f/2,Y,z1)]; a.quad(q,c,st,w)
def winR(X,y0,y1,z0,z1,n,c='#1d2632',f=.55,st='none',w=0,arch=0):
    d=(y1-y0)/n
    for i in range(n):
        u=y0+d*(i+.5); q=[(X,u-d*f/2,z0),(X,u+d*f/2,z0),(X,u+d*f/2,z1)]+([(X,u,z1+d*f*.5)] if arch else [])+[(X,u-d*f/2,z1)]; a.quad(q,c,st,w)
def lerp(p,q,t): return tuple(i+(j-i)*t for i,j in zip(p,q))
def line(p,q,c,w=1): a.raw('<path d="M%.1f %.1fL%.1f %.1f" stroke="%s" stroke-width="%s"/>'%(*p,*q,c,w))
def hip(x0,x1,y0,y1,z,h,c,d=None,lift=0,n=10):  # 庑殿／歇山顶，d 是正脊两端内缩
    ym=(y0+y1)/2; d=(y1-y0)/2 if d is None else d
    A1,B1,C1=(x0,y1,z+lift),(x1,y1,z+lift),(x1,y0,z+lift); M1=((x0+x1)/2,y1,z-lift*.4); M2=(x1,ym,z-lift*.4); R0,R1=(x0+d,ym,z+h),(x1-d,ym,z+h)
    a.quad([A1,lerp(A1,M1,.35)[:2]+(z,),M1,lerp(B1,M1,.35)[:2]+(z,),B1,R1,R0],c,INK,1.2); a.quad([B1,(x1,y1-(y1-y0)*.18,z),M2,(x1,y0+(y1-y0)*.18,z),C1,R1],shade(c,.66),INK,1.2)
    for i in range(1,n): line(a.p(*lerp((x0,y1,z+.5),(x1,y1,z+.5),i/n)),a.p(*lerp(R0,R1,i/n)),shade(c,.75),.9)
    if d<(x1-x0)/2: line(a.p(*R0),a.p(*R1),INK,4.4); line(a.p(*R0),a.p(*R1),shade(c,1.35),2.4)
def gable(x0,x1,y0,y1,z,h,c,wall,n=8,e=3):  # 双坡顶，山墙朝右
    ym=(y0+y1)/2
    a.quad([(x1,y0,z),(x1,y1,z),(x1,ym,z+h)],shade(wall,.68),INK,1.1); a.quad([(x0-e,y1+e,z-2),(x1+e,y1+e,z-2),(x1+e,ym,z+h),(x0-e,ym,z+h)],c,INK,1.2)
    a.quad([(x1+e,y1+e,z-2),(x1+e,ym,z+h),(x1+e,y0-e,z-2),(x1+e,y0-e+3,z-2),(x1+e,ym,z+h-3),(x1+e,y1+e-3,z-2)],shade(c,.6),INK,.9)
    for i in range(1,n): line(a.p(*lerp((x0-e,y1+e,z-2),(x1+e,y1+e,z-2),i/n)),a.p(*lerp((x0-e,ym,z+h),(x1+e,ym,z+h),i/n)),shade(c,.75),.8)
def flag(x,y,z,h=20):
    X,Y=a.p(x,y,z); a.raw(f'<path d="M{X} {Y}V{Y-h}" stroke="{INK}" stroke-width="1.6"/><path d="M{X} {Y-h}h16v10h-16z" fill="#d8232f" stroke="{INK}" stroke-width=".8"/><path d="M{X} {Y-h}h8v5h-8z" fill="#1d3f94"/><circle cx="{X+4}" cy="{Y-h+2.5}" r="1.5" fill="#fff"/>')
def lantern(X,Y,r=4.6): a.raw(f'<ellipse cx="{X}" cy="{Y}" rx="{r}" ry="{r*1.1:.1f}" fill="#ff4b33" stroke="{INK}" stroke-width="1"/><path d="M{X-r*.4:.1f} {Y+r:.1f}h{r*.8:.1f}v{r*.6:.1f}h-{r*.8:.1f}z" fill="{GOLD}"/>')
def steps(x0,x1,y,z,n,c='#efe9dc',run=3):  # 从台基向左下走的台阶
    for i in range(n): a.box(x0,x1,y+(n-1-i)*0,y+run*(n-i),z*i/n,z*(i+1)/n,c,w=.6)
def trees(L,r=6,c='#4c9a45'):
    for x,y in L: a.tree(x,y,r,c)

# ---- 立法院 ----
a=A(152); ground(); a.T(-14,14,34,66,0,'#cfc6b2')
def block(x0,x1,y0,y1,h,c,n,m,rows,top='#a7aca4',arch=0,trim='#f6efe0'):
    a.box(x0,x1,y0,y1,0,h,c,top)
    for r in range(rows):
        lo=h*r/rows+h/rows*.25; hi=lo+h/rows*.42; win(y1,x0+2,x1-2,lo,hi,n,arch=arch); winR(x1,y0+2,y1-2,lo,hi,m,arch=arch)
        z=h*(r+1)/rows-1.6; a.L(y1,x0,x1,z,z+1.6,trim); a.R(x1,y0,y1,z,z+1.6,shade(trim,.72))
block(-66,66,-40,8,32,'#e3c39a',14,5,2); block(-24,24,-30,22,44,'#efd9b8',4,5,3)
a.box(-20,20,22,32,0,4,'#efe9dc')
for u in(-16,-6,6,16): a.box(u-1.8,u+1.8,28,31,4,28,'#fffaf0',w=.8)
a.box(-22,22,21,33,28,33,'#fffaf0'); a.L(22.2,-13,13,35,42,'#7a2f22',st=GOLD,w=1); flag(0,0,44,24)
for x in(-64,-52,-40,-28,28,40,52,64):  # 太阳花
    X,Y=a.p(x,48); a.raw(f'<path d="M{X} {Y}v-13" stroke="#3c8a3f" stroke-width="2.2"/><circle cx="{X}" cy="{Y-15}" r="6.2" fill="#ffc928" stroke="{INK}" stroke-width="1"/><circle cx="{X}" cy="{Y-15}" r="2.9" fill="#6d3f1c"/>')
a.save('legislative-yuan',.98)

# ---- 行政院 ----
a=A(154); ground(); a.T(-10,10,40,66,0,'#cfc6b2'); a.T(-60,60,50,58,0,'#8d8f94')
c='#b98a5a'
block(-70,70,-46,-14,34,c,14,3,3,'#8f8a7c'); block(-70,-44,-14,24,34,c,3,4,3,'#8f8a7c'); 
block(-26,26,-20,16,46,'#c99a68',6,4,4,'#8f8a7c'); block(-13,13,-12,18,60,'#c99a68',3,3,5,'#8f8a7c'); a.box(-15,15,-14,20,60,63,'#f3e6d2'); flag(0,3,63,22)
a.box(-18,18,18,34,0,13,'#d8b489'); a.L(34,-15,-6,0,9,'#2e3a48'); a.L(34,-4,4,0,9,'#2e3a48'); a.L(34,6,15,0,9,'#2e3a48')
block(44,70,-14,24,34,c,3,4,3,'#8f8a7c'); trees([(-66,44),(-50,44),(-34,44),(34,44),(50,44),(66,44)],5.5)
a.save('executive-yuan',.98)

# ---- 中兴新村牌楼 ----
a=A(160); ground('#86b56c'); a.T(-26,26,-60,66,0,'#8d8f94'); 
for y in range(-54,66,18): a.T(-1,1,y,y+9,0,'#f5f0da')
trees([(-60,-44),(-44,-48),(44,-48),(60,-44)],9); 
def gate(xs,hs,y,pc,rc):
    for i,x in enumerate(xs): a.box(x-4,x+4,y-4,y+4,0,hs[i],pc); a.box(x-6,x+6,y-6,y+6,0,8,'#d9d3c6')
G='#2f8a68'
for x in(-54,54): a.box(x-4.5,x+4.5,2,11,0,46,'#f2ead8'); a.box(x-7,x+7,0,13,0,9,'#cfc8b8')
a.box(-54,-28,4,9,36,46,'#c8402f'); a.box(28,54,4,9,36,46,'#c8402f')
hip(-62,-26,-4,17,48,11,G,7,4,8); hip(26,62,-4,17,48,11,G,7,4,8)
for x in(-28,28): a.box(x-5,x+5,1.5,11.5,0,66,'#f2ead8'); a.box(x-7.5,x+7.5,-1,14,0,11,'#cfc8b8')
a.box(-28,28,4,9,50,66,'#c8402f'); a.L(9.2,-20,20,53,63,'#1f4f8f',st=GOLD,w=1.4)
for u in(-14,-5,4,13): a.L(9.4,u-2.4,u+2.4,55.5,60.5,GOLD)
hip(-40,40,-7,20,70,16,G,10,6,14); trees([(-62,48),(-44,52),(44,52),(62,48)],7)
a.save('zhongxing')

# ---- 中正纪念堂 ----
a=A(166); ground('#8fb878',-70,70,-66,66); W='#fbfaf6'
a.box(-58,58,-58,52,0,8,W); a.box(-49,49,-49,43,8,16,W); a.box(-41,41,-41,35,16,24,W)
for i in range(9): a.box(-11,11,35,62-i*3,i*2.6,(i+1)*2.6,W,w=.5)
for i in range(9): a.L(62-i*3+.1,-3.5,3.5,i*2.6,(i+1)*2.6,'#c9d6df')
for s in(-1,1): 
    for y in(46,56): X,Y=a.p(s*26,y+6); a.raw(f'<ellipse cx="{X}" cy="{Y}" rx="9" ry="4.6" fill="#d8453a" stroke="{INK}" stroke-width=".8"/>')
a.box(-29,29,-32,26,24,72,W); a.quad([(-10,26.2,24),(10,26.2,24),(10,26.2,52),(6,26.2,59),(0,26.2,62),(-6,26.2,59),(-10,26.2,52)],'#4a3a35',INK,1); a.R(29.2,-10,4,34,56,'#c9ccd2')
B='#2456b8'
a.fr(0,-3,70,75,30,30,38,38,'#c8402f'); a.fr(0,-3,75,91,40,40,22,22,B); 
for i in range(1,10): 
    t=i/10; line(a.p(-40+80*t,37,75),a.p(-22+44*t,19,91),shade(B,.7)); line(a.p(40,-43+80*t,75),a.p(22,-25+44*t,91),shade(B,.45))
a.fr(0,-3,91,97,20,20,20,20,'#c8402f'); a.fr(0,-3,97,122,27,27,2.5,2.5,B)
for i in range(1,8): 
    t=i/8; line(a.p(-27+54*t,24,97),a.p(0,-.5,121),shade(B,.7)); line(a.p(27,-30+54*t,97),a.p(2,-3,121),shade(B,.45))
X,Y=a.p(0,-3,124); a.raw(f'<circle cx="{X}" cy="{Y-2}" r="4.4" fill="{GOLD}" stroke="{INK}" stroke-width="1.1"/>')
a.save('cks-hall')

# ---- 台北故宫 ----
a=A(158)
a.raw(f'<path d="M10 118Q52 34 96 74Q134 22 176 76Q222 50 248 122L128 170Z" fill="#5f9a5b" stroke="{INK}" stroke-width="1.2"/><path d="M134 40Q176 60 200 130L128 160Z" fill="#4c8449"/>')
ground('#9cc487',-74,74,-40,66); Yw='#f1d9a0'; G='#2f9476'
a.box(-68,68,-34,30,0,12,Yw); win(30,-66,-16,2,8,6,'#a9834a',arch=1); win(30,16,66,2,8,6,'#a9834a',arch=1)
def hall(x0,x1,y0,y1,z,h,rh,d): 
    a.box(x0,x1,y0,y1,z,z+h,Yw); win(y1,x0+2,x1-2,z+3,z+h-4,max(2,int((x1-x0)/8)),'#8c4a2f'); winR(x1,y0+2,y1-2,z+3,z+h-4,2,'#5f3020'); hip(x0-5,x1+5,y0-5,y1+5,z+h,rh,G,d,3,max(6,int((x1-x0)/6)))
hall(-64,-42,-14,8,12,16,12,14); hall(-34,34,-28,12,12,24,14,18); a.box(-20,20,-20,4,48,58,Yw); hip(-27,27,-26,10,58,16,G,12,3,10); hall(42,64,-14,8,12,16,12,14)
for i in range(6): a.box(-12,12,30,48-i*3,i*2,(i+1)*2,'#fbf3df',w=.5)
for x in(-6,6): pass
a.box(-24,24,58,61,0,14,'#fffaf0'); 
for u in(-17,-6,5,16): a.L(61.2,u-3,u+5,0,9,'#7f9f77')
hip(-28,28,54,65,14,6,'#3d6fc0',4,2,8); trees([(-62,50),(-44,54),(44,54),(62,50)],6)
a.save('palace-museum',.98)

# ---- 故宫南院 ----
a=A(150); a.raw(f'<ellipse cx="128" cy="176" rx="118" ry="52" fill="#7fae66" stroke="{INK}" stroke-width="1.2"/><path d="M22 186Q70 150 128 176T236 178Q214 214 128 226Q50 220 22 186Z" fill="#4aa3cf" stroke="{INK}" stroke-width="1"/><path d="M60 196h22M108 206h26M160 198h22" stroke="#c4e8f6" stroke-width="2"/>')
a.raw(f'<path d="M96 166C120 122 170 104 226 118C222 142 206 160 178 172C150 180 118 178 96 166Z" fill="#cfe6ee" stroke="{INK}" stroke-width="1.4"/>'+''.join(f'<path d="M{118+i*16} {147-i*4:.0f}L{122+i*14} {176-i*3}" stroke="#7fa9ba" stroke-width="1.2"/>' for i in range(7)))
a.raw(f'<path d="M22 168C40 122 104 78 214 84C232 86 240 98 232 108C190 98 134 112 104 158C92 176 44 184 22 168Z" fill="#23262d" stroke="{INK}" stroke-width="1.6"/><path d="M28 164C52 122 112 88 212 90" fill="none" stroke="#5a606c" stroke-width="2.4"/>')
random.seed(2)
for i in range(46):
    t=random.random(); x=40+t*170; y=150-math.sin(t*1.5)*58+random.uniform(-6,10)*(1.3-t); a.raw(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{random.uniform(1.4,3):.1f}" fill="#6d7583"/>')
a.raw(f'<path d="M40 214Q100 178 156 172" fill="none" stroke="{INK}" stroke-width="8"/><path d="M40 214Q100 178 156 172" fill="none" stroke="#f2ede0" stroke-width="5.4"/>')
for x,y in((206,176),(222,166),(190,190)): a.raw(f'<circle cx="{x}" cy="{y}" r="7" fill="#4c9a45" stroke="{INK}"/>')
a.save('palace-south')

# ---- 奇美博物馆 ----
def pediment(x0,x1,y,z,h,c='#fbfaf6',d=10):
    m=(x0+x1)/2; a.quad([(x1,y-d,z),(x1,y,z),(m,y,z+h),(m,y-d,z+h)],shade(c,.72),INK,1); a.quad([(x0,y,z),(x1,y,z),(m,y,z+h)],c,INK,1.2)
def columns(x0,x1,y,z0,z1,n,c='#fffdf6',r=1.9):
    for i in range(n): u=x0+(x1-x0)*i/(n-1); a.box(u-r,u+r,y-2*r,y,z0,z1,c,w=.8)
a=A(152); ground('#93c47f'); a.T(-12,12,34,66,0,'#e8dfca')
block(-68,68,-36,12,30,W,14,5,2,'#d9dcd8',arch=0,trim='#d8d2c0'); block(-68,-48,-38,20,36,W,2,5,2,'#d9dcd8'); block(48,68,-38,20,36,W,2,5,2,'#d9dcd8')
a.box(-26,26,-28,16,0,42,W); cyl(0,-6,22,42,58,W); cyl(0,-6,20,58,62,'#dfe5ea',dome=25)
for i in(-14,-7,0,7,14): X,Y=a.p(0,-6,62); a.raw(f'<path d="M{X+i*1.5} {Y}Q{X+i*1.3} {Y-18} {X} {Y-24}" fill="none" stroke="#9fb0bd" stroke-width="1.2"/>')
a.box(-2.5,2.5,-8.5,-3.5,86,95,W,w=.9); a.box(-26,26,16,30,0,5,W); win(16.2,-20,20,6,28,4,'#5a6672'); columns(-23,23,29,5,34,6); a.box(-27,27,14,31,34,39,W); pediment(-27,27,31,39,13)
X,Y=a.p(0,52); a.raw(f'<ellipse cx="{X}" cy="{Y}" rx="17" ry="9" fill="#5fb4dc" stroke="{INK}" stroke-width="1.2"/><path d="M{X} {Y}v-14M{X} {Y-13}q-9 0-10 12M{X} {Y-13}q9 0 10 12" fill="none" stroke="#e9f7ff" stroke-width="2"/>'); trees([(-62,44),(-44,48),(44,48),(62,44)],6)
a.save('chimei')

# ---- 莒光楼 ----
a=A(170); ground('#9cc07c'); a.box(-52,52,-44,36,0,10,'#cfc9bd'); a.box(-40,40,-34,26,10,34,'#d8d2c4')
win(26.2,-34,34,12,24,3,'#5c2a20',f=.5,arch=1); winR(40.2,-28,20,14,24,2,'#46201a',arch=1); a.box(-44,44,-38,30,34,38,'#fffaf0')
R='#c43c2c'; O='#e9b23c'
def storey(r,z,h,o,rh,n):
    a.box(-r,r,-r-4,r-4,z,z+h,'#f6e8cf'); win(r-3.8,-r+2,r-2,z+2,z+h-3,3,'#8c3a2a',f=.6); winR(r+.2,-r-2,r-6,z+2,z+h-3,3,'#5f261c',f=.6); 
    for u in(-r-3,-r/3,r/3,r+3): a.box(u-1.3,u+1.3,r-3,r-.5,z,z+h,R,w=.7)
    hip(-r-o,r+o,-r-4-o,r-4+o,z+h,rh,O,r*.75,4,n)
storey(27,38,17,10,11,12); storey(19,66,14,8,20,10)
X,Y=a.p(0,-4,102); a.raw(f'<circle cx="{X}" cy="{Y}" r="3.6" fill="#ff5a3c" stroke="{INK}"/>')
for i in range(5): a.box(-10,10,36,51-i*3,i*2,(i+1)*2,'#efe9dc',w=.5)
trees([(-62,50),(62,50),(-46,56),(46,56)],7)
a.save('juguang')

# ---- 淡水红毛城 ----
a=A(164); ground('#82b566'); a.T(-8,8,34,66,0,'#cbb894'); RD='#b7402f'
a.box(-42,42,-42,34,0,6,'#a2584a'); a.box(-36,36,-36,28,6,62,RD,'#8f8a80')
for z in(20,40): win(28.2,-30,30,z,z+9,3,'#fff3df',f=.42,arch=1); win(28.3,-30,30,z+1,z+8,3,'#2e3a48',f=.3,arch=1); winR(36.2,-30,22,z,z+9,3,'#cbbfae',f=.42,arch=1); winR(36.3,-30,22,z+1,z+8,3,'#1d2632',f=.3,arch=1)
a.L(28.4,-7,7,6,22,'#4a2a20',st='#fff3df',w=1.4)
a.box(-38,38,-38,30,62,65,'#fff3df')
for u in range(-36,37,12): a.box(u-3,u+3,-38,-33,65,71,RD,w=.8)
for v in range(-24,31,11): a.box(-38,-33,v-3,v+3,65,71,RD,w=.8)
for v in range(-24,31,11): a.box(33,38,v-3,v+3,65,71,RD,w=.8)
for u in range(-26,30,11): a.box(u-3,u+3,25,30,65,71,RD,w=.8)
for x,y in((-38,30),(38,30),(38,-38)): cyl(x,y,6.5,48,72,RD); X,Y=a.p(x,y,72); a.raw(f'<path d="M{X-9.5} {Y}L{X} {Y-14}L{X+9.5} {Y}Q{X} {Y+7} {X-9.5} {Y}Z" fill="#8d2f24" stroke="{INK}" stroke-width="1.1"/>')
for i,c in enumerate(('#f2a33a','#d8232f','#f7f4ea','#2f5fb8','#ffd23f')):  # 历代旗杆（示意，不画具体国旗）
    X,Y=a.p(-62+i*13,52); a.raw(f'<path d="M{X} {Y}v-34" stroke="{INK}" stroke-width="1.6"/><path d="M{X} {Y-34}h12v8h-12z" fill="{c}" stroke="{INK}" stroke-width=".8"/>')
trees([(30,54),(46,52),(62,48)],7)
a.save('fort-san-domingo')

# ---- 安平古堡 ----
a=A(170); ground('#8fb878'); BR='#b5573c'
def brick(x0,x1,y0,y1,z0,z1):
    a.box(x0,x1,y0,y1,z0,z1,BR,'#d9b08c')
    for k in range(int(z0)+4,int(z1),4): a.L(y1,x0,x1,k,k+.7,'#8f3f2a'); a.R(x1,y0,y1,k,k+.7,'#642a1c')
    a.box(x0,x1,y1-2,y1,z1,z1+4,'#f0e2c8',w=.7); a.box(x1-2,x1,y0,y1,z1,z1+4,'#f0e2c8',w=.7)
brick(-62,62,-54,44,0,16); brick(-46,46,-42,28,16,32)
for i in range(7): a.box(-9,9,28,60-i*3.2,i*4.4,(i+1)*4.4,'#e8d8bc',w=.6)
a.box(-34,2,-32,6,32,50,'#f7f1e2'); win(6.2,-32,0,35,45,3,'#4a6a60'); gable(-34,2,-32,6,50,14,'#c4603c','#f7f1e2')
cyl(28,-14,9,32,92,'#fbfaf4'); 
for z in(48,66): X,Y=a.p(28,-14,z); a.raw(f'<rect x="{X-3}" y="{Y-2}" width="5" height="8" rx="2" fill="#3a4a58"/>')
cyl(28,-14,12,90,94,'#fbfaf4'); cyl(28,-14,7,94,104,'#dfe9ec'); X,Y=a.p(28,-14,104); a.raw(f'<path d="M{X-13} {Y+1}L{X} {Y-20}L{X+13} {Y+1}Q{X} {Y+10} {X-13} {Y+1}Z" fill="#d1432f" stroke="{INK}" stroke-width="1.2"/><path d="M{X} {Y-20}v-8" stroke="{INK}" stroke-width="1.6"/>')
trees([(-66,54),(-48,57),(48,56),(66,52)],8,'#3f8a44')
a.save('anping-fort')

# ---- 赤崁楼 ----
a=A(168); ground('#86b56c'); a.box(-56,56,-46,30,0,14,'#b5573c','#d9b08c')
for k in(4,8,12): a.L(30,-56,56,k,k+.7,'#8f3f2a'); a.R(56,-46,30,k,k+.7,'#642a1c')
T='#c96a36'
def lou(cx,r,q,z,h1,h2):
    a.box(cx-r,cx+r,-28,12,z,z+h1,'#f4ead6'); win(12.2,cx-r+2,cx+r-2,z+2,z+h1-3,3,'#a8372c',f=.62); winR(cx+r+.2,-26,10,z+3,z+h1-4,2,'#6d2119')
    for u in(-r-4,-r/2.6,r/2.6,r+4): a.box(cx+u-1.4,cx+u+1.4,16,19,z,z+h1,'#b03527',w=.7)
    hip(cx-r-9,cx+r+9,-37,21,z+h1,11,T,q,5,12); a.box(cx-r+7,cx+r-7,-20,4,z+h1+8,z+h1+8+h2,'#f4ead6'); win(4.2,cx-r+8,cx+r-8,z+h1+11,z+h1+5+h2,3,'#a8372c',f=.62); hip(cx-r-1,cx+r+1,-29,13,z+h1+8+h2,18,T,q*.6,6,10)
lou(-1,33,17,14,20,20)
for i in range(4): a.box(-10,10,30,42-i*3,i*3.5,(i+1)*3.5,'#e8d8bc',w=.6)
for x in(-62,-48,-34,-20,20,34,48,62):  # 赑屃御碑
    X,Y=a.p(x,52); a.raw(f'<ellipse cx="{X}" cy="{Y}" rx="7.5" ry="4.4" fill="#9aa09a" stroke="{INK}" stroke-width="1"/><circle cx="{X-7}" cy="{Y-1}" r="2.6" fill="#9aa09a" stroke="{INK}" stroke-width=".9"/><path d="M{X-3} {Y-2}v-15q4-4 8 0v15z" fill="#c4c9c2" stroke="{INK}" stroke-width="1"/>')
a.save('chihkan')

# ---- 九份 ----
a=A(150); a.raw(f'<path d="M8 206Q40 120 96 70Q132 26 176 44Q226 90 248 206Q128 246 8 206Z" fill="#5f9a5b" stroke="{INK}" stroke-width="1.3"/><path d="M150 40Q210 80 236 208Q190 226 150 226Z" fill="#4c8449"/>')
def house(x,y,w,d,h,wall,roofc):  # x,y 为画面坐标
    global a
    a.cx,a.b=x,y; a.box(-w,w,-d,d,-8,h,wall); win(d+.1,-w+1,w-1,h*.35,h*.8,3,'#ffd56b',f=.62,st=INK,w=.6); winR(w+.1,-d+1,d-1,h*.35,h*.75,2,'#c99a3f',f=.55); a.L(d+.2,-w,w,-1,1,'#7a2f22'); gable(-w,w,-d,d,h,10,roofc,wall,6,3)
for x,y,w,d,h,c,r in((150,84,15,11,18,'#8a5a3a','#3d434d'),(196,108,14,11,18,'#d9c7a0','#4a3a36'),(108,104,16,12,20,'#7a4a30','#3d434d'),(168,136,17,12,22,'#9c4a34','#2f343d'),(214,154,13,11,18,'#c9b48c','#3d434d'),(76,140,15,12,20,'#d9c7a0','#4a3a36'),(126,160,20,13,26,'#6d3f28','#2f343d'),(184,186,16,12,20,'#8a5a3a','#3d434d'),(54,184,15,11,18,'#9c4a34','#3d434d')): house(x,y,w,d,h,c,r)
a.raw(f'<path d="M92 230L108 196L96 176L88 158" fill="none" stroke="{INK}" stroke-width="13"/><path d="M92 230L108 196L96 176L88 158" fill="none" stroke="#cfc4ac" stroke-width="10"/>'+''.join(f'<path d="M{93+i*2.1:.0f} {222-i*5}h11" stroke="#8d8268" stroke-width="1.3"/>' for i in range(5)))
for p,q in(((52,168),(100,192)),((112,186),(168,206)),((120,120),(168,152))):
    a.raw(f'<path d="M{p[0]} {p[1]}Q{(p[0]+q[0])/2} {(p[1]+q[1])/2+12} {q[0]} {q[1]}" fill="none" stroke="{INK}" stroke-width="1.2"/>')
    for t in(.1,.36,.62,.88): X,Y=lerp(p,q,t); lantern(round(X),round(Y+6+20*t*(1-t)),5)
a.save('jiufen')

# ---- 北港朝天宫：三开间并列、黄瓦，前有香炉和鞭炮 ----
a=A(164); ground('#d1c2a2',-78,78,-50,66,side='#8a7a5c')
def temple(x0,x1,y0,y1,h,wall,tile,rh,up,doors,col='#c94335'):
    a.box(x0,x1,y0,y1,5,h,wall)
    d=(x1-x0)/doors
    for i in range(doors): u=x0+d*(i+.5); a.L(y1,u-d*.3,u+d*.3,5,h-8,'#3a1712',st=GOLD,w=1.2); a.L(y1,u-.5,u+.5,5,h-8,GOLD)
    a.R(x1,y0+5,y1-5,13,h-9,'#7f9a90',st='#caa04a',w=1)
    for i in range(doors+1): u=x0+d*i; a.box(u-1.8,u+1.8,y1+6,y1+10,5,h-3,col,w=.8)
    return roof(x0-7,x1+7,y0-6,y1+12,h-2,rh,up,tile)
a.box(-72,72,-34,32,0,5,'#dcd6ca')
temple(-68,-30,-26,8,30,'#a8372c','#e7b23a',13,7,2); temple(-26,30,-28,10,38,'#b23a2c','#e7b23a',18,10,3)
ym,zt=roof(-24,28,-26,16,58,15,10,'#e7b23a'); dragon(-9,1,zt+4); dragon(13,-1,zt+4); X,Y=a.p(2,ym,zt+5); a.raw(f'<circle cx="{X}" cy="{Y-9}" r="4.4" fill="#ff5a3c" stroke="{INK}"/>')
temple(34,70,-26,8,30,'#a8372c','#e7b23a',13,7,2)
for u in(-50,-16,2,20,52): X,Y=a.p(u,22,30); lantern(X,Y+2,4.4)
cyl(0,48,8,0,9,'#c9993a'); X,Y=a.p(0,48,9); a.raw(f'<path d="M{X-4} {Y}v-9M{X} {Y}v-12M{X+4} {Y}v-9" stroke="#d8453a" stroke-width="1.8"/><path d="M{X} {Y-13}c-6-8 6-11 0-20" fill="none" stroke="#fff" stroke-opacity=".8" stroke-width="3"/>')
for x in(-46,46):
    X,Y=a.p(x,50); a.raw(f'<path d="M{X} {Y}v-34" stroke="{INK}" stroke-width="2"/>'+''.join(f'<path d="M{X-4} {Y-32+i*5}h8v3.4h-8z" fill="{"#e0332a" if i%2 else "#ff6a4d"}" stroke="{INK}" stroke-width=".7"/>' for i in range(5))+f'<path d="M{X} {Y-4}l3-5 1 4 5-1-4 4 3 4-5-1-2 4-2-4-5 1 3-4z" fill="#ffd23f" stroke="{INK}" stroke-width=".7"/>')
a.save('beigang-temple',.95)

# ---- 鹿港龙山寺：素木、暗瓦、老榕树 ----
a=A(162); ground('#c2a98a',-76,76,-56,66); a.tree(-60,-44,14,'#3f7d45'); a.tree(60,-44,14,'#3f7d45')
a.box(-60,60,-40,22,0,5,'#cbbba2'); temple(-52,52,-34,0,34,'#8a5a3a','#7d4a3a',19,9,5,'#5f3d28')
a.box(-24,24,8,34,0,7,'#cbbba2')  # 戏台
for x,y in((-20,12),(20,12),(-20,30),(20,30)): a.box(x-1.8,x+1.8,y-1.8,y+1.8,7,34,'#5f3d28',w=.8)
X,Y=a.p(0,24,30); a.raw(f'<ellipse cx="{X}" cy="{Y}" rx="17" ry="8" fill="#a9764a" stroke="{INK}"/><ellipse cx="{X}" cy="{Y}" rx="10" ry="4.6" fill="#d9a865" stroke="{INK}" stroke-width=".8"/><ellipse cx="{X}" cy="{Y}" rx="4" ry="1.9" fill="#7d4a3a"/>')
roof(-30,30,2,44,34,15,9,'#8f5442'); 
for u in(-34,34): a.box(u-5,u+5,40,50,0,6,'#b8ada0',w=.9); X,Y=a.p(u,45,6); a.raw(f'<path d="M{X-6} {Y}q0-11 6-12q7 1 6 12z" fill="#9aa09a" stroke="{INK}"/><circle cx="{X-2}" cy="{Y-12}" r="4.4" fill="#aab0a9" stroke="{INK}"/>')
a.save('lukang-temple')

# ---- 八卦山大佛 ----
a=A(150)
a.raw(f'<path d="M10 210Q50 140 128 146Q206 140 246 210Q128 250 10 210Z" fill="#6aa65c" stroke="{INK}" stroke-width="1.3"/>')
for x,y,r in((34,196,12),(58,178,13),(222,196,12),(198,178,13),(44,214,9),(212,214,9)): a.raw(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#3f8a44" stroke="{INK}" stroke-width="1"/><circle cx="{x-3}" cy="{y-4}" r="{r*.5}" fill="#6db565"/>')
D='#3f444d'; L_='#666d79'
a.raw(f'<path d="M96 232L110 206H146L160 232Z" fill="#e8dfca" stroke="{INK}" stroke-width="1.1"/>'+''.join(f'<path d="M{109-i*3} {209+i*5}h{38+i*6}" stroke="#a99d84" stroke-width="1.2"/>' for i in range(5)))
a.raw(f'<ellipse cx="128" cy="198" rx="62" ry="14" fill="#c8c0ae" stroke="{INK}" stroke-width="1.2"/>')
for i in range(9): x=72+i*14; a.raw(f'<path d="M{x-9} 184Q{x} 202 {x+9} 184Q{x} 172 {x-9} 184Z" fill="#f0c7b2" stroke="{INK}" stroke-width="1"/>')
a.raw(f'<path d="M66 182Q62 160 92 152L164 152Q194 160 190 182Q128 196 66 182Z" fill="{D}" stroke="{INK}" stroke-width="1.5"/><path d="M88 158Q82 108 112 92L144 92Q174 108 168 158Q128 172 88 158Z" fill="{D}" stroke="{INK}" stroke-width="1.5"/><path d="M112 94Q128 126 122 162M110 104Q96 126 98 156M146 104Q160 126 158 156" fill="none" stroke="{L_}" stroke-width="2.4"/><path d="M104 160Q128 148 152 160Q144 170 128 169Q112 170 104 160Z" fill="{L_}" stroke="{INK}" stroke-width="1.1"/><path d="M76 176Q128 162 180 176" fill="none" stroke="{L_}" stroke-width="2.4"/><rect x="118" y="78" width="20" height="17" fill="{D}" stroke="{INK}" stroke-width="1.2"/><ellipse cx="128" cy="62" rx="23" ry="27" fill="{D}" stroke="{INK}" stroke-width="1.5"/><path d="M104 60Q100 36 128 32Q156 36 152 60Q142 46 128 46Q114 46 104 60Z" fill="#23262d" stroke="{INK}"/><ellipse cx="128" cy="31" rx="10" ry="8" fill="#23262d" stroke="{INK}"/><path d="M104 60v16M152 60v16" stroke="{INK}" stroke-width="5"/><path d="M114 62q5 3 10 0M132 62q5 3 10 0M121 77q7 4 14 0M128 62v9" fill="none" stroke="#aab1bd" stroke-width="1.8"/><circle cx="128" cy="53" r="2.2" fill="{GOLD}"/>')
a.save('baguashan')

# ---- 佛光山大佛 ----
a=A(178); ground('#93c47f',-70,70,-56,62); a.box(-44,44,-40,40,0,12,'#e8dcc0'); a.box(-30,30,-28,28,12,30,'#d9c79c'); a.box(-22,22,-20,20,30,42,'#c98a3a')
win(28.2,-28,28,15,26,5,'#8a5a2a',arch=1); winR(30.2,-26,26,15,26,5,'#5f3d1c',arch=1)
g1='#f2bd3a'; g2='#c98d1f'
def buddha(X,Y,s):
    a.raw(f'<g transform="translate({X} {Y}) scale({s})"><path d="M-20 0Q-26-40-20-74Q-14-92 0-92Q14-92 20-74Q26-40 20 0Q0 8-20 0Z" fill="{g1}" stroke="{INK}" stroke-width="{1.5/s**.5:.1f}"/><path d="M6 4Q14 2 20 0Q26-40 20-74Q15-88 6-91Q16-50 6 4Z" fill="{g2}"/><path d="M-10-82Q0-56 2 2M-16-60Q-6-40-8 0" fill="none" stroke="#a87318" stroke-width="2"/><path d="M-20-70Q-32-50-24-28L-16-34ZM19-70Q34-70 30-94L23-93Q24-80 14-76Z" fill="{g1}" stroke="{INK}" stroke-width="1.3"/><ellipse cy="-106" rx="12.5" ry="15" fill="{g1}" stroke="{INK}" stroke-width="1.4"/><path d="M-13-108Q-13-123 0-124Q13-123 13-108Q0-118-13-108Z" fill="#2f5fb0" stroke="{INK}"/><circle cy="-124" r="5" fill="#2f5fb0" stroke="{INK}"/><path d="M-7-105q3 2 5 0M2-105q3 2 5 0M-4-97q4 2.4 8 0" fill="none" stroke="#7a4a12" stroke-width="1.5"/></g>')
X,Y=a.p(0,4,44); a.raw(f'<ellipse cx="{X}" cy="{Y}" rx="31" ry="10" fill="#f6d9a0" stroke="{INK}" stroke-width="1.2"/>'); buddha(X,Y,1)
for x,y in((-58,20),(-58,46),(-36,54),(-14,54),(14,54),(36,54),(58,46),(58,20)):
    X,Y=a.p(x,y); a.raw(f'<ellipse cx="{X}" cy="{Y}" rx="6.5" ry="3" fill="#d9c79c" stroke="{INK}" stroke-width=".8"/>'); buddha(X,Y,.2)
a.save('foguangshan')

# ======== 自然景观 ========
def P(d,fill='none',w=1.3,st=INK,x=''): a.raw(f'<path d="{d}" fill="{fill}" stroke="{st}" stroke-width="{w}" {x}/>')
def disc(c,cy=184,rx=118,ry=46,side='#8a7a5c'):
    a.raw(f'<ellipse cx="128" cy="{cy+6}" rx="{rx}" ry="{ry}" fill="{side}" stroke="{INK}" stroke-width="1.2"/><ellipse cx="128" cy="{cy}" rx="{rx}" ry="{ry}" fill="{c}" stroke="{INK}" stroke-width="1.2"/>')
def pine(x,y,k=1,c='#2f6b3a'): P(f'M{x} {y-18*k:.1f}l{6*k:.1f} {11*k:.1f}h{-3*k:.1f}l{4*k:.1f} {8*k:.1f}h{-14*k:.1f}l{4*k:.1f} {-8*k:.1f}h{-3*k:.1f}z',c,.9)
def bush(x,y,r=8,c='#3f8a44'): a.raw(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" stroke="{INK}" stroke-width="1"/><circle cx="{x-r*.3:.1f}" cy="{y-r*.35:.1f}" r="{r*.5:.1f}" fill="{shade(c,1.3)}"/>')
def waves(L,c='#c4e8f6',w=2): 
    for x,y,l in L: P(f'M{x} {y}q{l/4} -4 {l/2} 0t{l/2} 0',w=w,st=c)
def cloud(x,y,k=1,o=1): a.raw(f'<path transform="translate({x} {y}) scale({k})" d="M-24 8Q-34 6-30-3Q-24-10-16-6Q-12-18 0-16Q12-18 15-7Q28-10 29 1Q30 9 20 8Z" fill="#fff" fill-opacity="{o}" stroke="{INK}" stroke-width="1.1"/>')

# ---- 日月潭 ----
a=A(); disc('#7fb768',176,120,52)
P('M12 168Q34 112 66 126Q96 70 134 116Q168 78 196 120Q226 112 244 168Q128 136 12 168Z','#4f8f56'); P('M66 126Q52 140 50 158Q34 160 20 164Q38 116 66 126ZM134 116Q120 134 118 151Q90 150 74 154Q88 82 134 116Z','#69a968',0,'none')
a.raw(f'<ellipse cx="128" cy="184" rx="98" ry="34" fill="#3aa0c8" stroke="{INK}" stroke-width="1.3"/><path d="M60 172Q128 152 196 172Q150 166 128 168Q100 166 60 172Z" fill="#8fd0e4"/>'); waves([(52,190,30),(100,206,34),(160,204,26),(172,180,24)])
a.raw(f'<ellipse cx="124" cy="184" rx="22" ry="8" fill="#d9c79c" stroke="{INK}"/>'); 
for x,y,r in((112,178,8),(136,178,8),(124,172,11)): bush(x,y,r)
a.cx,a.b=196,134
for i in range(6):  # 慈恩塔
    r=9-i*.8; a.box(-r,r,-r,r,i*11,i*11+8,'#f4ead6',w=.8); a.fr(0,0,i*11+8,i*11+12,r+4.5,r+4.5,r-1,r-1,'#c8402f',w=.8)
a.fr(0,0,68,84,2,2,.6,.6,'#f3cf6b',w=.8)
P('M52 200l34 0l-6 9h-22z','#fffaf0'); P('M60 200v-9h18v9z','#e0452f'); P('M57 191h24l-3-4h-18z','#ffd23f',1)
a.save('sun-moon-lake')

# ---- 阿里山：神木、小火车、云海 ----
a=A(); a.raw(f'<circle cx="178" cy="62" r="24" fill="#ffb347" stroke="{INK}" stroke-width="1.2"/>'); P('M10 178Q50 92 92 128Q136 66 172 116Q214 88 246 178Z','#6f9fb0'); P('M10 178Q50 92 92 128Q70 140 64 178Z','#8fbac6',0,'none')
for x,y,k in((30,130,.9),(66,122,.8),(150,120,.9),(214,128,1),(116,124,.8)): cloud(x,y+10,k,.95)
disc('#6da35a',188,120,42)
def giant(x,y,h,w):
    P(f'M{x-w} {y}Q{x-w*.5} {y-h*.5} {x-w*.45} {y-h}h{w*.9}Q{x+w*.5} {y-h*.5} {x+w} {y}q-{w*.5} 4 -{w} 0t-{w} 0Z','#8a5636'); P(f'M{x-w*.3} {y-4}V{y-h}M{x+w*.25} {y-8}V{y-h}',st='#5f3820',w=1.6)
    for dx,dy,r in((-w*1.5,-h*.72,15),(w*1.6,-h*.8,16),(-w,-h*.98,17),(w,-h*1.04,17),(0,-h*1.14,20)): bush(round(x+dx,1),round(y+dy,1),r,'#2f6b3a')
giant(50,184,108,13); giant(214,180,88,11)
P('M14 206Q128 178 244 196',w=9,st='#5a4636'); P('M14 203Q128 175 244 193M14 209Q128 181 244 199',w=1.8,st='#c9d2da')
def car(x,y,t,c,loco=0):
    a.raw(f'<g transform="translate({x} {y}) rotate({t})">'+(f'<path d="M-24-6h30v-16h16v-10h-19v10h-27z" fill="#2b3038" stroke="{INK}" stroke-width="1.4"/><path d="M-24-22h27v16h-27z" fill="#363d48" stroke="{INK}" stroke-width="1.2"/><path d="M3-36h21v4h-21z" fill="#d8322b" stroke="{INK}"/><path d="M8-30h10v8h-10z" fill="#ffe6a0" stroke="{INK}"/><path d="M-18-22l-2-14h10l-2 14z" fill="#2b3038" stroke="{INK}" stroke-width="1.2"/><circle cx="-24" cy="-14" r="3.4" fill="#ffd23f" stroke="{INK}"/><path d="M-26-6h50v4h-50z" fill="#d8322b" stroke="{INK}"/>' if loco else f'<path d="M-20-28h40v24h-40z" fill="{c}" stroke="{INK}" stroke-width="1.4"/><path d="M-23-33h46v5h-46z" fill="#f3e6d2" stroke="{INK}" stroke-width="1.1"/><path d="M-16-24h9v9h-9zM-4-24h9v9h-9zM8-24h9v9h-9z" fill="#ffe6a0" stroke="{INK}" stroke-width=".9"/>')+''.join(f'<circle cx="{w}" cy="-1" r="4.6" fill="#59616e" stroke="{INK}" stroke-width="1.2"/>' for w in(-14,0,14))+'</g>')
car(186,186,3,'#d8322b'); car(140,185,-1,'#d8322b'); car(92,189,-6,'',1); cloud(66,142,.5,.9); cloud(82,148,.32,.9)
for x,y in((30,220),(76,224),(180,220),(214,212),(130,226)): pine(x,y,.9)
a.save('alishan')

# ---- 太鲁阁：大理石峡谷 ----
a=A(); disc('#6f9f5e',196,120,42); P('M100 238Q112 206 126 180Q132 150 124 104L142 104Q148 150 146 180Q150 210 172 236Q134 242 100 238Z','#49c2c9'); waves([(116,220,24),(126,196,14),(138,230,20)],'#d6f6f7')
P('M8 192L22 70L62 34L110 52L124 104L126 180L100 234Q40 226 8 192Z','#c9ced3'); P('M62 34L110 52L124 104L126 180L100 234L88 170L78 96Z','#98a1aa'); P('M248 190L236 62L200 28L158 48L142 104L146 180L172 234Q226 222 248 190Z','#dfe3e6'); P('M200 28L158 48L142 104L146 180L172 234L176 160L184 90Z','#aeb6be')
P('M14 140Q40 118 80 130M12 166Q44 146 86 156M26 92Q50 78 78 92M190 72Q216 62 236 82M182 124Q214 106 242 122M178 170Q214 148 246 158',w=3,st='#7f8a95'); P('M18 152Q44 132 82 142M184 100Q214 84 240 100M180 146Q212 128 244 140',w=2.2,st='#fff')
P('M22 70Q30 44 62 34Q92 32 110 52Q90 62 74 54Q60 74 40 66Q34 78 22 70ZM158 48Q176 24 200 28Q228 36 236 62Q218 72 206 58Q190 70 178 54Q166 62 158 48Z','#3f8a44')
P('M178 152v-14q8-12 18 0v18zM206 160v-14q8-12 18 0v18z','#2a2f38'); P('M176 156L232 170',w=5,st='#5b616b')
P('M108 128Q134 146 158 124',w=5.4); P('M108 128Q134 146 158 124',w=3,st='#e0332a'); P('M108 122Q134 134 158 118M116 125v8M126 128v8M136 129v8M146 126v7',w=1.4,st='#e0332a')
a.save('taroko')

# ---- 清水断崖 ----
a=A(); a.raw(f'<ellipse cx="128" cy="184" rx="120" ry="52" fill="#1f6fae" stroke="{INK}" stroke-width="1.2"/>'); P('M36 150Q120 160 150 196Q160 220 150 234Q60 232 20 206Z','#37b3c8',0,'none'); P('M36 150Q104 160 124 194Q134 216 124 232Q60 230 20 206Z','#8fe3dc',0,'none')
def cliff(d,shadow,c): P(d,c); P(shadow,shade(c,.72),0,'none')
cliff('M120 150Q140 96 166 60Q190 38 214 70Q238 110 244 160Q200 176 120 150Z','M190 50Q176 100 180 164Q150 160 120 150Q140 96 166 60Q178 48 190 50Z','#8fae9a')
cliff('M56 176Q70 92 104 42Q128 18 152 50Q176 100 178 168Q120 196 56 176Z','M122 30Q102 90 108 184Q80 184 56 176Q70 92 104 42Q112 32 122 30Z','#7c9b84')
cliff('M10 204Q10 110 40 50Q58 22 80 48Q108 110 112 190Q70 220 10 204Z','M56 34Q46 100 50 208Q30 210 10 204Q10 110 40 50Q48 38 56 34Z','#6f8f74')
P('M40 50Q58 22 80 48Q90 72 96 100Q82 86 74 104Q64 84 54 102Q44 84 30 98Q32 70 40 50ZM104 42Q128 18 152 50Q162 74 168 100Q152 84 142 100Q130 82 118 96Q108 78 92 82Q96 56 104 42ZM166 60Q190 38 214 70Q226 92 232 112Q216 96 206 110Q194 90 182 104Q170 84 158 88Q156 74 166 60Z','#4f9a50')
P('M22 160L48 154M58 152L104 148M116 142L168 136',w=3.6,st='#e8e2d2'); P('M10 206Q60 222 112 192Q150 188 178 170Q214 174 244 162',w=3.4,st='#f2fbfb'); waves([(120,214,30),(176,200,32),(80,226,24),(190,184,24)]); 
a.save('qingshui')

# ---- 雪霸：大霸尖山（四面绝壁的岩塔）与旁边的小霸尖山 ----
a=A(); a.raw('<ellipse cx="128" cy="206" rx="116" ry="32" fill="#0005"/>')
P('M150 120L196 84L250 186L236 214L140 214Z','#7d93a3'); P('M196 84L250 186L236 214L196 214L188 140Z','#5c7182',0,'none')          # 远山
P('M10 206L46 160L84 128L108 116L150 114L178 132L214 168L246 206Q190 230 128 230Q60 230 10 206Z','#8b9384'); P('M150 114L178 132L214 168L246 206Q200 226 150 229L158 176L142 140Z','#626b62',0,'none')
P('M108 116L92 150L62 200M84 128L58 168L40 206M128 130L122 176L112 224M150 114L142 140L158 176L150 228M178 132L186 170L202 214',w=1.5,st='#4d554e')
P('M92 150L104 146L122 176L100 188ZM186 170L200 176L206 196L192 192Z','#a3aa9a',0,'none')
# 岩塔：左亮、中、右暗三个面，顶面微斜
P('M84 128L88 84L80 52L104 36L112 80L108 134L92 138Z','#cbb79c'); P('M104 36L112 80L108 134L140 138L148 118L142 84L148 30Z','#a8927a'); P('M148 30L142 84L148 118L140 138L170 132L178 122L172 88L180 48Z','#6f5f50')
P('M80 52L104 36L148 30L180 48L156 54L118 56Z','#8fae72',1.3); P('M104 36L148 30L166 40L126 44Z','#a9c489',0,'none')
P('M83 66L107 58L145 58L176 68M88 86L111 82L142 84L173 90M86 106L110 106L146 104L175 108M90 122L109 122L144 124L172 122',w=1.7,st='#54473b')
P('M94 46L98 78L94 100L98 134M126 56L122 84L130 106L124 136M158 54L156 86L162 110L156 134',w=1.3,st='#54473b')
P('M112 80L122 84L120 104L110 106ZM130 60L142 58L142 82L132 84Z','#bfa98d',0,'none')
# 小霸
P('M190 150L194 118L208 98L222 112L228 152L212 160Z','#a8927a'); P('M208 98L222 112L228 152L212 160L206 126Z','#6f5f50'); P('M192 134L206 130L226 136',w=1.3,st='#54473b')
P('M20 214Q60 184 100 206Q150 192 188 206Q220 194 240 210Q190 234 128 234Q60 234 20 214Z','#4f8f4c',1.2)
random.seed(9)
for x,y in sorted([(random.randint(28,230),random.randint(198,226)) for _ in range(34)],key=lambda q:q[1]):
    if ((x-128)/108)**2+((y-204)/27)**2<1: pine(x,y,.95,random.choice(['#2f6b3a','#3b8046','#276035']))
P('M18 178Q44 166 66 176Q84 166 98 178Q72 188 18 178Z','#fff',0,'none','fill-opacity=".85"'); P('M176 184Q198 172 216 180Q234 174 248 186Q214 194 176 184Z','#fff',0,'none','fill-opacity=".85"')
a.save('xueba')

# ---- 阳明山：连绵的圆顶火山群、小油坑喷气口、擎天岗草原与水牛 ----
a=A(); disc('#8cc46f',188,120,46)
P('M14 178Q30 122 62 110Q88 104 102 140L104 186Z','#7fb27f'); P('M150 184Q168 112 204 104Q234 112 244 180Z','#6ea474'); P('M204 104Q234 112 244 180L214 184Q222 134 204 104Z','#578a60',0,'none')
P('M44 194Q64 128 96 88Q108 72 122 82Q132 64 148 76Q160 74 168 94Q196 140 214 192Q130 212 44 194Z','#5fa554'); P('M148 76Q160 74 168 94Q196 140 214 192Q190 200 164 202Q176 130 148 76Z','#43834a',0,'none')
P('M122 82Q116 106 104 126M148 76Q150 96 158 112M96 88Q90 112 74 140',w=1.6,st='#38713f')
# 小油坑：山腰崩开的灰白硫磺坑
P('M92 188Q84 160 100 142Q108 128 124 132Q142 126 150 146Q164 164 154 190Q124 200 92 188Z','#d8d0bb',1.4); P('M124 132Q142 126 150 146Q164 164 154 190Q144 194 134 195Q146 160 124 132Z','#b3a98f',0,'none')
P('M100 176Q108 164 118 170Q124 158 134 168Q146 166 146 180Q124 192 100 176Z','#f2dc3c',1); P('M100 152l8 8M116 142l4 12M138 146l-5 10M150 164l-8 4',w=1.5,st='#8a8069')
def steam(d,w,o): P(d,w=w,st='#fff',x=f'stroke-opacity="{o}"')
steam('M112 166Q100 140 114 118Q126 96 110 70Q102 52 114 36',15,.9); steam('M134 166Q146 142 134 120Q124 100 140 78Q150 60 140 44',12,.85); steam('M122 168Q124 146 124 128',12,.9); steam('M114 36Q120 26 114 18M140 44Q146 34 142 26',7,.6)
# 水牛
a.raw(f'<g transform="translate(62 204) scale(1.05)"><path d="M-20-2v13M-13-1v13M8-1v13M15-2v13" stroke="{INK}" stroke-width="5.4"/><path d="M-24-14Q-22-25-6-24Q10-27 18-20Q26-14 21-2Q0 6-21 0Q-27-6-24-14Z" fill="#5d5a5c" stroke="{INK}" stroke-width="1.5"/><path d="M-22-18Q-36-22-39-12Q-41-3-34-2Q-26-3-21-9Z" fill="#6d696b" stroke="{INK}" stroke-width="1.4"/><path d="M-29-19Q-40-32-27-37Q-33-28-24-20ZM-25-19Q-20-34-8-32Q-18-28-20-18Z" fill="#e6dcc2" stroke="{INK}" stroke-width="1.1"/><circle cx="-32" cy="-13" r="1.5" fill="{INK}"/><path d="M21-16q7 6 4 16" fill="none" stroke="{INK}" stroke-width="1.8"/></g>')
for x,y in((160,216),(170,221),(180,214),(190,220),(200,211),(210,215),(150,223),(218,206)): P(f'M{x} {y}q-1-10 3-17',w=1.5,st='#9c8f55'); P(f'M{x+3} {y-16}q3-6 9-7',w=4,st='#fdf3dc')
P('M224 192v-20M224 180l-8-8M224 178l8-8',w=3.6,st='#5f3d28'); [bush(x,y,r,'#f59ac0') for x,y,r in((213,168,9),(235,168,9),(224,160,11))]
a.save('yangmingshan')

# ---- 野柳女王头：昂首的侧脸、后梳的高发髻、细长的颈 ----
a=A(); disc('#d9b878',200,120,38,'#a8864e'); P('M150 168Q210 158 246 190Q250 206 230 218Q196 216 176 204Q156 190 150 168Z','#3aa0c8',1); P('M150 168Q156 190 176 204Q196 216 230 218',w=3,st='#f1fbfd'); waves([(190,184,26),(204,200,24)])
P('M62 214Q74 196 100 194Q116 186 142 192Q168 198 176 216Q120 232 62 214Z','#b98a52'); P('M72 208Q112 196 168 208M82 200Q114 190 156 199',w=1.5,st='#7d5528')
# 颈
P('M104 200Q112 168 112 146Q112 136 106 128L142 118Q138 138 140 156Q142 182 154 202Q130 210 104 200Z','#cfa066',1.5); P('M130 122L142 118Q138 138 140 156Q142 182 154 202Q146 206 134 206Q128 160 130 122Z','#a3763e',0,'none'); P('M112 152Q126 158 140 152M111 168Q126 174 142 168M108 184Q128 190 147 184',w=1.4,st='#8a5f30')
# 头：左为脸（额、鼻、唇、下巴），右上为发髻
F='M72 80Q70 90 66 97Q60 106 57 111Q57 115 65 115Q62 119 65 122Q62 125 66 128Q64 136 74 138Q90 140 104 132Q124 134 142 122Q164 112 184 88Q208 62 204 38Q198 20 172 22Q130 24 98 44Q78 58 72 80Z'
P(F,'#e0b57a',1.7)
P('M84 62Q92 78 90 96Q96 108 92 120Q100 130 104 132Q124 134 142 122Q164 112 184 88Q208 62 204 38Q198 20 172 22Q130 24 98 44Q90 50 84 62Z','#bd8a4c',1.2)
P('M198 28Q206 36 204 46Q200 68 184 88Q164 112 142 122Q124 134 104 132Q146 112 168 82Q190 54 198 28Z','#8f6432',0,'none')
P('M92 60Q134 38 200 34M92 78Q138 60 202 52M94 96Q138 84 190 78M98 114Q128 108 164 102',w=1.7,st='#6d4a22')
for x,y in((112,58),(130,50),(150,45),(172,40),(110,74),(128,66),(148,60),(170,56),(188,50),(112,92),(130,85),(150,79),(168,74),(112,106),(130,102),(146,96)): a.raw(f'<ellipse cx="{x}" cy="{y}" rx="3.4" ry="2.3" transform="rotate(-20 {x} {y})" fill="#6d4a22"/>')
P('M71 92Q77 88 83 92M73 96Q77 98 81 96',w=1.7,st='#6d4a22'); P('M65 122Q70 123 74 121',w=1.5,st='#6d4a22')
P(F,w=1.7)
for x,y,k in((34,206,.8),(48,222,.62)): a.raw(f'<g transform="translate({x} {y}) scale({k})"><path d="M-6 0Q-4-14-6-22h12Q4-14 7 0Z" fill="#c9995a" stroke="{INK}" stroke-width="1.4"/><path d="M-17-22Q-14-38 0-38Q16-38 18-22Q0-16-17-22Z" fill="#d6a868" stroke="{INK}" stroke-width="1.5"/></g>')
a.save('yehliu')

# ---- 三仙台八拱桥 ----
a=A(); a.raw(f'<ellipse cx="128" cy="178" rx="122" ry="54" fill="#2c86c0" stroke="{INK}" stroke-width="1.2"/>'); P('M6 184Q14 148 52 142Q74 160 60 186Q44 206 20 200Q8 194 6 184Z','#8d9298'); P('M12 180Q20 152 50 148Q62 160 52 174Q34 184 12 180Z','#7fb768',1)
P('M168 156Q176 100 196 92Q204 60 218 92Q236 84 244 156Q236 178 204 178Q176 176 168 156Z','#6d7a6a'); P('M218 92Q236 84 244 156Q236 178 210 178Q222 130 218 92Z','#4c5850'); P('M176 116Q184 98 196 92Q204 60 218 92Q230 88 236 104Q224 116 214 104Q204 120 194 108Q184 124 176 116Z','#4f9a50')
arc=''.join(f'q{8} -{16 if 1<i<6 else 13} 17 -{2.6}' for i in range(8)); P('M44 176'+arc,w=9); P('M44 176'+arc,w=6,st='#f4f1e6'); P('M44 170'+arc,w=1.6,st='#d8453a')
for i in range(9): x=44+17*i; y=176-2.6*i; P(f'M{x} {y:.0f}v12',w=5); P(f'M{x} {y:.0f}v11',w=2.8,st='#d9d4c4')
waves([(60,212,34),(120,200,30),(170,206,32),(96,222,26),(120,146,24)]); P('M8 198Q30 214 58 190M168 164Q200 186 244 164',w=2.6,st='#eaf8fb')
a.save('sanxiantai')

# ---- 龟山岛 ----
a=A(); a.raw(f'<ellipse cx="128" cy="176" rx="122" ry="54" fill="#2c86c0" stroke="{INK}" stroke-width="1.2"/>'); P('M4 172Q30 150 60 168Q76 190 50 204Q24 206 4 172Z','#9fe6e0',0,'none')
P('M66 170Q74 100 116 78Q150 62 180 100Q206 130 212 164Q236 168 246 178Q220 186 196 182Q120 198 66 170Z','#4f8f56'); P('M150 74Q168 84 180 100Q206 130 212 164Q236 168 246 178Q220 186 196 182Q176 186 156 186Q172 128 150 74Z','#397244',0,'none')
P('M100 92Q112 130 98 180M130 72Q144 124 134 188M166 86Q182 130 172 185M78 134Q134 116 200 134M70 158Q134 142 210 158',w=2,st='#2f5f3a')
P('M70 166Q56 152 40 146Q22 140 16 154Q16 168 32 172Q52 180 74 176Z','#a58f6e'); P('M22 146Q34 138 48 150Q34 152 22 146Z','#4f8f56',1); a.raw('<circle cx="25" cy="156" r="2.6" fill="#1b1f27"/>'); P('M17 162q6 4 12 2',w=1.6); cloud(20,128,.45,.85); cloud(30,114,.32,.75)
P('M10 170Q40 190 76 180Q130 200 198 186Q230 190 248 180',w=2.6,st='#eaf8fb'); waves([(60,212,34),(130,216,34),(180,204,28)])
P('M118 208l30 0l-5 8h-20z','#fff'); P('M126 208v-7h14v7z','#e0452f',1)
a.save('guishan')

# ---- 鹅銮鼻灯塔 ----
a=A(178); ground('#86b56c',-70,70,-60,60); a.T(-70,70,44,60,0,'#3aa0c8',st=INK,w=1); a.T(-70,70,42,45,0,'#f0e2b8'); 
a.box(-46,46,-40,36,0,10,'#fbfaf4','#8fc276'); 
for u in range(-42,46,12): a.L(36.1,u,u+4,3,7,'#4a5560'); a.R(46.1,u*.8,u*.8+4,3,7,'#39424c')
a.box(-34,-4,-20,14,10,30,'#fbfaf4'); win(14.1,-32,-6,14,25,3,'#2f6f9a'); gable(-34,-4,-20,14,30,11,'#c4603c','#fbfaf4',7)
X0=[]; 
def taper(x,y,r0,r1,z0,z1,c):
    X,Y=a.p(x,y); i=f'g{len(a.o)}'; a.raw(f'<defs><linearGradient id="{i}"><stop offset="0" stop-color="{shade(c,1.2)}"/><stop offset=".5" stop-color="{c}"/><stop offset="1" stop-color="{shade(c,.62)}"/></linearGradient></defs><path d="M{X-r0} {Y-z0}L{X-r1} {Y-z1}A{r1} {r1*.5} 0 0 0 {X+r1} {Y-z1}L{X+r0} {Y-z0}A{r0} {r0*.5} 0 0 1 {X-r0} {Y-z0}Z" fill="url(#{i})" stroke="{INK}" stroke-width="1.4"/><ellipse cx="{X}" cy="{Y-z1}" rx="{r1}" ry="{r1*.5}" fill="{shade(c,.8)}" stroke="{INK}"/>')
    return X,Y
X,Y=taper(20,0,18,13,10,108,'#fbfaf4')
for z in(34,60,86): a.raw(f'<rect x="{X-4}" y="{Y-z-4}" width="6" height="10" rx="3" fill="#39424c"/>')
taper(20,0,17,17,106,111,'#2b3038'); taper(20,0,9.5,9.5,111,128,'#ffe58a'); P(f'M{X-5} {Y-112}v-16M{X+5} {Y-112}v-16M{X} {Y-109}v-16',w=1.4); P(f'M{X-13} {Y-128}Q{X-9} {Y-146} {X} {Y-148}Q{X+9} {Y-146} {X+13} {Y-128}Q{X} {Y-120} {X-13} {Y-128}Z','#2b3038'); P(f'M{X} {Y-148}v-9',w=1.8)
P(f'M{X-12} {Y-120}L{X-84} {Y-140}V{Y-104}Z','#fff3a8',0,'none','fill-opacity=".75"')
trees([(-60,34),(-58,20),(60,34),(60,18)],7)
a.save('eluanbi')

# ---- 高美湿地 ----
a=A(); disc('#c98f6a',184,120,50); a.raw('<ellipse cx="128" cy="184" rx="112" ry="44" fill="#f0a469"/><ellipse cx="140" cy="176" rx="86" ry="30" fill="#ffd08a"/>'); P('M40 170h60M140 160h64M60 196h50M160 200h48M100 214h60',w=2.6,st='#fff0cf'); a.raw(f'<circle cx="60" cy="112" r="21" fill="#ff7a4a" stroke="{INK}" stroke-width="1.2"/><path d="M42 184h36M48 190h24M44 178h32" stroke="#ff7a4a" stroke-width="3"/>')
def turbine(x,y,h,r,t):
    P(f'M{x-3.4} {y}L{x-1.6} {y-h}h3.2L{x+3.4} {y}Z','#fbfaf4',1.1)
    for k in range(3): a.raw(f'<path transform="translate({x} {y-h}) rotate({t+k*120})" d="M-1 0Q-5-{r*.3:.0f} 0-{r}Q3-{r*.4:.0f} 1.4 0Z" fill="#fff" stroke="{INK}" stroke-width="1.1"/>')
    a.raw(f'<circle cx="{x}" cy="{y-h}" r="3.6" fill="#d9dde2" stroke="{INK}" stroke-width="1.1"/>')
turbine(226,156,62,28,40); turbine(178,154,92,40,10); turbine(118,150,76,34,65)
P('M44 232Q92 204 96 190Q102 174 150 170',w=11); P('M44 232Q92 204 96 190Q102 174 150 170',w=8,st='#a9764a'); P('M44 232Q92 204 96 190Q102 174 150 170',w=8,st='#6d4527',x='stroke-dasharray="1.4 4.4" stroke-linecap="butt"')
for x,y in((180,212),(194,218),(206,206),(30,196),(38,204)): P(f'M{x} {y}q-6-10-4-16M{x} {y}q0-10 1-18M{x} {y}q5-9 6-14',w=2,st='#4f8a3f')
P('M150 206l4-9q4-5 8 0l-2 5q-5 4-7 0M154 206v7M157 205v8',w=1.4); a.raw('<ellipse cx="157" cy="200" rx="6" ry="3.6" fill="#fff" stroke="#1b1f27"/>')
a.save('gaomei')

# ---- 台江：黑面琵鹭 ----
a=A(); disc('#5aa8b8',198,120,40,'#6d7f5a'); waves([(40,196,30),(170,214,34),(180,190,28),(70,220,28)],'#cdeef2')
for x,y,k in((30,186,1),(60,176,.8),(222,184,1.1),(196,174,.8)): P(f'M{x} {y}l-10 14M{x} {y}l0 16M{x} {y}l10 14M{x} {y}v-12',w=2.6*k,st='#6d4527'); bush(x-8,y-14,11*k); bush(x+8,y-15,11*k); bush(x,y-22,12*k)
P('M124 150L118 208M142 150L146 210',w=4.6); P('M118 208l-9 3M118 208l5 5M146 210l-9 3M146 210l6 4',w=2.4)
P('M92 126Q104 92 140 96Q178 100 208 138Q182 142 170 152Q140 166 110 156Q92 146 92 126Z','#fdfdfa',1.6); P('M134 112Q172 112 206 138Q176 136 160 146Q138 146 134 112Z','#e3e7ea',1.2); P('M150 122Q170 124 188 134M144 132Q160 134 172 140',w=1.4,st='#aeb6bd')
P('M94 132Q74 110 84 84Q90 66 84 56L104 52Q112 72 104 90Q102 100 114 104Z','#fdfdfa',1.6); a.raw(f'<ellipse cx="95" cy="50" rx="15" ry="13" fill="#fdfdfa" stroke="{INK}" stroke-width="1.6"/>'); P('M104 42Q122 44 128 74Q120 66 117 74Q113 62 107 66Q110 56 104 54Z','#fbf0c4',1.2)
P('M92 42Q82 42 80 52Q72 66 60 88Q48 92 46 104Q50 114 62 108Q70 102 70 92Q84 70 94 60Q100 50 92 42Z','#23262d',1.4); a.raw('<circle cx="91" cy="49" r="2.8" fill="#d8322b"/>'); P('M90 72Q98 78 106 74',w=3,st='#f2c14a')
a.save('taijiang')

# ---- 垦丁：大尖山与沙滩 ----
a=A(); a.raw(f'<ellipse cx="128" cy="186" rx="121" ry="50" fill="#e9cf94" stroke="{INK}" stroke-width="1.2"/>'); P('M10 178Q30 146 80 142Q180 132 236 164Q200 172 150 170Q70 168 10 178Z','#6aa65c'); P('M96 148Q120 110 138 62Q146 46 156 66Q172 120 206 152Q150 166 96 148Z','#7f9a72'); P('M146 52Q152 54 156 66Q172 120 206 152Q180 158 154 158Q160 104 146 52Z','#5a7552',0,'none'); P('M138 62Q146 46 156 66Q160 82 164 92Q152 88 146 98Q138 86 128 90Z','#a9b59a',1)
P('M8 192Q60 176 116 194Q170 212 236 206Q196 236 128 236Q40 232 8 192Z','#35b6cf'); P('M8 192Q60 176 116 194Q170 212 236 206',w=5,st='#f4fdfd'); waves([(56,212,34),(110,222,34),(160,220,26)])
def palm(x,y,h,l): 
    P(f'M{x} {y}Q{x+l*.3} {y-h*.5} {x+l} {y-h}',w=6); P(f'M{x} {y}Q{x+l*.3} {y-h*.5} {x+l} {y-h}',w=3.6,st='#a9764a'); X,Y=x+l,y-h
    for q in('q-12-16-30-6q14 0 28 10','q-6-20-24-24q10 10 20 26','q4-20 24-24q-10 10-20 26','q14-14 30-2q-14 0-28 6','q-18-2-28 14q12-8 26-10','q18-2 28 16q-12-10-26-12'): P(f'M{X} {Y}{q}Z','#3f9a4a',1.1)
palm(44,186,74,-8); palm(66,182,54,10)
def umbrella(x,y,c): P(f'M{x} {y}v-26',w=2.2); P(f'M{x-20} {y-22}Q{x-14} {y-40} {x} {y-41}Q{x+14} {y-40} {x+20} {y-22}Q{x+13} {y-27} {x+7} {y-22}Q{x} {y-27} {x-7} {y-22}Q{x-13} {y-27} {x-20} {y-22}Z',c); P(f'M{x-7} {y-22}Q{x-6} {y-36} {x} {y-41}Q{x+6} {y-36} {x+7} {y-22}Q{x} {y-27} {x-7} {y-22}Z','#fff',1)
umbrella(150,196,'#e8452f'); umbrella(200,200,'#ffb52e'); P('M162 196l16 3l-3 4l-17-3z','#fff',1); a.raw(f'<circle cx="112" cy="184" r="5" fill="#ff7a4a" stroke="{INK}"/>')
a.save('kenting')

# ======== 大学 ========
# ---- 台大椰林大道 ----
a=A(156); ground('#86b56c'); a.T(-15,15,-10,66,0,'#cfc6b2'); a.T(-1,1,-10,66,0,'#f3ead6')
c='#b5704c'; block(-54,54,-52,-22,30,c,10,3,2,'#8f7a6a',arch=1); block(-18,18,-54,-16,46,c,3,4,2,'#8f7a6a',arch=1); gable(-18,18,-54,-16,46,13,'#7a4636',c,7); a.L(-15.8,-8,8,0,20,'#3a2620',st='#f3e6d2',w=1.4)
def royal(x,y,h=46):
    X,Y=a.p(x,y); P(f'M{X} {Y}V{Y-h}',w=6.4); P(f'M{X} {Y}V{Y-h}',w=4,st='#c9c4b4'); P(f'M{X} {Y-h}v-9',w=4.4,st='#5fae4f')
    Y-=h+8
    for q in('q-11-12-23 3q12-4 23 0','q11-12 23 3q-12-4-23 0','q-13-2-18 14q9-9 18-10','q13-2 18 14q-9-9-18-10','q-5-14-15-15q8 6 13 16','q5-14 15-15q-8 6-13 16'): P(f'M{X} {Y}{q}Z','#3f9a4a',1)
for y in(6,30,54): royal(-26,y); royal(26,y)
for y in(18,42): X,Y=a.p(-19,y); bush(X,Y-3,4.6,'#e8639a'); X,Y=a.p(19,y); bush(X,Y-3,4.6,'#e8639a')
a.save('ntu',.98)

# ---- 成大榕园 ----
a=A(154); ground('#8fc276'); block(-60,60,-56,-30,28,'#b5573c',10,3,2,'#9c8f84',arch=1); block(-12,12,-58,-26,40,'#b5573c',2,3,2,'#9c8f84',arch=1)
P('M112 194Q118 170 108 144L148 144Q140 170 152 194Q142 188 136 196Q130 188 124 196Q118 190 112 194Z','#8a6242'); P('M120 188Q124 168 118 148M132 190Q132 168 134 148M142 186Q138 168 142 148',w=1.8,st='#5f3f28')
for x in(80,92,164,178): P(f'M{x} 142V180',w=3,st='#8a6242')
for x,y,r in((62,126,22),(194,126,22),(84,104,28),(172,104,28),(108,132,22),(150,132,22),(128,90,34)): a.raw(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#3f8a44" stroke="{INK}" stroke-width="1.4"/>')
a.raw('<g fill="#3f8a44"><circle cx="128" cy="112" r="30"/><circle cx="92" cy="116" r="22"/><circle cx="164" cy="116" r="22"/></g><g fill="#6db565"><circle cx="116" cy="76" r="15"/><circle cx="74" cy="92" r="11"/><circle cx="160" cy="90" r="12"/><circle cx="54" cy="118" r="8"/><circle cx="186" cy="116" r="8"/><circle cx="104" cy="112" r="9"/><circle cx="140" cy="110" r="9"/></g>')
for x,y in((96,206),(172,204)): P(f'M{x-13} {y}h26v4h-26zM{x-10} {y+4}v6M{x+10} {y+4}v6',"#c98a4e",1.2)
a.save('ncku')

# ======== 同类共用 ========
# ---- 官署 ----
a=A(154); ground(); a.T(-12,12,32,66,0,'#cfc6b2'); c='#c4694a'
block(-64,64,-40,4,34,c,12,4,2,'#8f9a90',arch=1); block(-24,24,-34,16,42,'#f0e4cc',4,5,2,'#cfc8b8',arch=1); cyl(0,-8,15,42,54,'#f0e4cc'); cyl(0,-8,14,54,57,'#4f8f7d',dome=19); a.box(-1.6,1.6,-9.6,-6.4,74,84,'#f0e4cc',w=.8)
a.box(-22,22,16,28,0,5,'#efe9dc'); columns(-19,19,27,5,31,5); a.box(-23,23,14,29,31,36,'#fffaf0'); pediment(-23,23,29,36,11,'#fffaf0'); flag(-54,-18,34); flag(54,-18,34)
trees([(-62,40),(-46,46),(-30,50),(30,50),(46,46),(62,40)],6)
a.save('office',.98)

# ---- 大学 ----
a=A(158); ground('#8fc276'); a.T(-60,60,28,36,0,'#e0d6be'); a.T(-8,8,8,66,0,'#e0d6be'); c='#b8604a'
block(-66,-14,-40,4,30,c,5,4,2,'#8f7a6a',arch=1); block(14,66,-40,4,30,c,5,4,2,'#8f7a6a',arch=1); block(-14,14,-42,10,38,c,3,5,2,'#8f7a6a',arch=1)
a.box(-11,11,-20,8,38,84,'#d98a6a'); a.box(-13,13,-22,10,84,88,'#f6efe0'); a.fr(0,-6,88,110,11,14,1,1,'#3d6f8f')
X,Y=a.p(0,8.3,70); a.raw(f'<ellipse cx="{X}" cy="{Y}" rx="6.8" ry="8.4" transform="skewY(0)" fill="#fffdf4" stroke="{INK}" stroke-width="1.3"/><path d="M{X} {Y}v-5M{X} {Y}l3.6 2.4" stroke="{INK}" stroke-width="1.6"/>'); a.L(10.2,-5,5,0,17,'#3a2620',st='#f3e6d2',w=1.4)
X,Y=a.p(44,52); P(f'M{X-17} {Y-10}v11q17 9 34 0v-11z','#2b3038'); P(f'M{X-32} {Y-14}L{X} {Y-29}L{X+32} {Y-14}L{X} {Y+1}Z','#3a414d',1.4); P(f'M{X} {Y-14}Q{X+20} {Y-14} {X+23} {Y+4}',w=2,st='#ffc928'); a.raw(f'<circle cx="{X+23}" cy="{Y+6}" r="3" fill="#ffc928" stroke="{INK}"/>')
trees([(-62,16),(-44,18),(-26,18),(-60,48),(-44,54),(-28,58),(30,16)],6.5)
a.save('university',.98)

# ---- 科学园区：晶圆厂 ----
a=A(160); ground('#9cc487'); a.T(-70,70,46,56,0,'#8d8f94'); a.box(-64,20,-50,32,0,34,'#dfe8ee','#c4d0d8')
for z in(6,16,26): a.L(32.1,-62,18,z,z+5,'#4aa3cf'); a.R(20.1,-48,30,z,z+5,'#2f7296')
for x in(-54,-40,-26): cyl(x,-34,5,34,46,'#f1f4f6')
for x in(-50,-30): a.box(x,x+13,-14,2,34,42,'#b4c2cc')
a.box(26,60,-44,10,0,60,'#6fc3e6','#d6ecf5')
for z in range(8,60,9): a.L(10.1,26,60,z,z+1.4,'#e4f6fd'); a.R(60.1,-44,10,z,z+1.4,'#9fd0e4')
for u in(37,48): a.L(10.1,u,u+1,0,60,'#e4f6fd')
X,Y=a.p(-22,6,74); a.raw(f'<defs><linearGradient id="wf" x2="1" y2="1"><stop offset="0" stop-color="#ffd1f0"/><stop offset=".35" stop-color="#a9e4ff"/><stop offset=".7" stop-color="#c9b8ff"/><stop offset="1" stop-color="#ffe9a8"/></linearGradient></defs><circle cx="{X}" cy="{Y}" r="33" fill="url(#wf)" stroke="{INK}" stroke-width="2"/>'+''.join(f'<path d="M{X+i*8} {Y-math.sqrt(1089-64*i*i):.0f}V{Y+math.sqrt(1089-64*i*i):.0f}M{X-math.sqrt(1089-64*i*i):.0f} {Y+i*8}H{X+math.sqrt(1089-64*i*i):.0f}" stroke="#4a5a7a" stroke-width="1"/>' for i in range(-3,4))+f'<path d="M{X-24} {Y-14}Q{X-14} {Y-28} {X} {Y-28}" fill="none" stroke="#fff" stroke-width="4" stroke-opacity=".85"/>')
X,Y=a.p(40,38); P(f'M{X-19} {Y-6}h38M{X-19} {Y}h38M{X-19} {Y+6}h38M{X-6} {Y-16}v32M{X} {Y-16}v32M{X+6} {Y-16}v32',w=2.6,st='#d9a92e'); a.raw(f'<rect x="{X-13}" y="{Y-11}" width="26" height="22" rx="2" fill="#23262d" stroke="{INK}"/><rect x="{X-6}" y="{Y-5}" width="12" height="10" fill="#4a5568"/>')
trees([(-64,40),(-48,40),(-60,62),(-40,62),(-20,62)],5.5)
a.save('science-park')

# ---- 石化厂 ----
a=A(160); ground('#b9b7ae'); 
cyl(-50,-46,5,0,96,'#9aa4ae'); X,Y=a.p(-50,-46,98); P(f'M{X-6} {Y}Q{X-12} {Y-14} {X} {Y-34}Q{X+2} {Y-20} {X+9} {Y-20}Q{X+12} {Y-6} {X+5} {Y}Z','#ff8a2a'); P(f'M{X-3} {Y}Q{X-5} {Y-10} {X+1} {Y-18}Q{X+6} {Y-8} {X+3} {Y}Z','#ffe06a',0,'none')
for x,y,r,h in((-22,-46,8,92),(4,-48,7,112),(30,-46,9,80),(54,-46,6,98)):
    cyl(x,y,r,0,h,'#d5dce2'); X,Y=a.p(x,y); 
    for z in range(16,h-6,18): P(f'M{X-r*1.5:.0f} {Y-z}A{r*1.5:.0f} {r*.8:.0f} 0 0 0 {X+r*1.5:.0f} {Y-z}',w=2.2,st='#e08a2e')
for z in(12,22): 
    line(a.p(-60,-22,z),a.p(64,-22,z),INK,5); line(a.p(-60,-22,z),a.p(64,-22,z),'#6fb0c8' if z>15 else '#d8b03a',3)
for x in(-56,-28,0,28,58): a.box(x-1.2,x+1.2,-23,-21,0,24,'#7d8790',w=.6)
for x,y in((-44,8),(0,8),(44,8),(-22,44),(24,44)): cyl(x,y,16,0,20,'#f4f3ee'); X,Y=a.p(x,y); P(f'M{X-19.5} {Y-9}A19.5 11 0 0 0 {X+19.5} {Y-9}',w=2.6,st='#3d8fc0')
for x,y in((-58,46),(58,46)): X,Y=a.p(x,y); a.raw(f'<path d="M{X-7} {Y+2}v-8M{X+7} {Y+2}v-8" stroke="{INK}" stroke-width="2"/><circle cx="{X}" cy="{Y-12}" r="11" fill="#fbfaf4" stroke="{INK}" stroke-width="1.3"/><path d="M{X-10} {Y-12}h20" stroke="#d8453a" stroke-width="2"/>')
a.save('petrochem',.88,12)

# ---- 钢铁厂 ----
a=A(162); ground('#a8a59c'); 
for x,h in((-60,104),(-44,88)): cyl(x,-44,5,0,h,'#8f6a5a'); X,Y=a.p(x,-44,h); cloud(X+6,Y-12,.62,.8)
a.box(-20,60,-52,-14,0,40,'#7f8f9c'); 
for i in range(4): gable(-20+i*20,0+i*20,-52,-14,40,8,'#a9b7c2','#7f8f9c',4,0)
win(-13.9,-18,58,20,32,8,'#ffb347')
taper(-34,6,24,17,0,44,'#7a4a3a'); taper(-34,6,18,13,44,70,'#8f5a45'); taper(-34,6,9,9,70,86,'#5f6a74')
for z in(16,32): X,Y=a.p(-34,6,z); P(f'M{X-22+z*.12:.0f} {Y}A22 11 0 0 0 {X+22-z*.12:.0f} {Y}',w=2.4,st='#d9a92e')
X,Y=a.p(-34,6,86); P(f'M{X+5} {Y+3}L{X+58} {Y+34}',w=9); P(f'M{X+5} {Y+3}L{X+58} {Y+34}',w=6,st='#8d98a3')
P('M112 184Q126 190 130 200L146 208',w=11); P('M112 184Q126 190 130 200L146 208',w=8,st='#ff7a1a'); P('M112 184Q126 190 130 200L146 208',w=3.4,st='#ffe27a')
X,Y=a.p(28,20); P(f'M{X-20} {Y-22}h40l-6 27q-14 7-28 0z','#4a525c',1.5); a.raw(f'<ellipse cx="{X}" cy="{Y-22}" rx="20" ry="8" fill="#ff8a2a" stroke="{INK}" stroke-width="1.4"/><ellipse cx="{X}" cy="{Y-22}" rx="12" ry="4" fill="#ffe27a"/>')
def coil(x,y): X,Y=a.p(x,y); a.raw(f'<path d="M{X-12} {Y-12}l15-8a12 12 0 0 1 12 21l-15 9z" fill="#aeb9c3" stroke="{INK}" stroke-width="1.3"/><circle cx="{X-4}" cy="{Y-2}" r="13" fill="#d5dde4" stroke="{INK}" stroke-width="1.4"/><circle cx="{X-4}" cy="{Y-2}" r="8.6" fill="none" stroke="#7f8b96"/><circle cx="{X-4}" cy="{Y-2}" r="4.6" fill="#4a525c" stroke="{INK}"/>')
coil(4,52); coil(34,52); coil(62,44)
a.save('steel',.92,8)

# ---- 火力电厂 ----
a=A(166); ground('#a9b89a'); 
for i,x in enumerate((-54,-24,6,36)):
    h=104; cyl(x,-44,6,0,h,'#f1efe9',bands=[(z,z+11,'#d8453a') for z in(48,70,92)]); X,Y=a.p(x,-44,h); cloud(X+9,Y-12,.5,.85)
for x in(-56,-24,8): a.box(x,x+24,-30,-4,0,46,'#8aa3b4','#c4d0d8'); win(-3.9,x+2,x+22,10,16,3,'#e8f4fb'); win(-3.9,x+2,x+22,26,32,3,'#e8f4fb')
a.box(-62,40,2,24,0,24,'#c9d6dd','#e8eef2'); win(24.1,-60,38,9,17,11,'#4a7a94'); a.L(24.1,-62,40,20,23,'#e08a2e'); a.R(40.1,2,24,20,23,'#a5621e')
for x,y in((56,-8),(56,28)):
    X,Y=a.p(x,y); P(f'M{X-21} {Y}Q{X-19} {Y-26} {X} {Y-28}Q{X+19} {Y-26} {X+21} {Y}Q{X} {Y+15} {X-21} {Y}Z','#e6e2d6'); P(f'M{X} {Y-28}Q{X-10} {Y-14} {X-9} {Y+6}M{X} {Y-28}Q{X+10} {Y-14} {X+9} {Y+6}M{X-20} {Y-10}Q{X} {Y+3} {X+20} {Y-10}',w=1.2,st='#a39c88')
for x in(-46,-20,6): X,Y=a.p(x,50); P(f'M{X-17} {Y+5}Q{X-4} {Y-16} {X} {Y-16}Q{X+6} {Y-15} {X+17} {Y+5}Q{X} {Y+13} {X-17} {Y+5}Z','#2f333b'); P(f'M{X-8} {Y}l4-6M{X+2} {Y+3}l3-7',w=1.6,st='#6d7583')
X,Y=a.p(44,54); P(f'M{X+3} {Y-34}L{X-10} {Y-10}h8L{X-6} {Y+8}L{X+12} {Y-18}h-9z','#ffd23f',1.5)
a.save('thermal',.92,8)

# ---- 水力电厂 ----
a=A(); disc('#6da35a',192,120,44); P('M10 182Q20 90 62 62Q96 44 104 92L108 190Q50 204 10 182Z','#5a9455'); P('M246 182Q240 80 196 56Q160 42 154 92L150 190Q200 204 246 182Z','#46794a')
P('M72 96Q128 64 184 92Q176 104 128 106Q88 106 72 96Z','#3aa0c8'); waves([(98,90,26),(132,86,28)])
P('M70 98Q128 118 188 94L172 184Q128 204 88 184Z','#d5d3ca',1.5); P('M150 112Q172 106 188 94L172 184Q160 192 146 194Z','#aaa79b',0,'none'); P('M68 94Q128 116 190 90L188 98Q128 124 70 102Z','#f1efe6',1.2)
for i in range(3): x=104+i*20; P(f'M{x-6} 116h12v6h-12z','#4a525c',1); P(f'M{x-5} 122h10l4 70q-9 8-18 0z','#e6f7fb',1); P(f'M{x-2} 126l-2 64M{x+3} 126l2 64',w=1.6,st='#8fd0e4')
P('M78 194Q128 178 178 194Q196 222 150 234Q100 238 70 222Q60 208 78 194Z','#3aa0c8',1.2); a.raw(''.join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fff"/>' for x,y,r in((96,194,6),(108,198,8),(124,200,8),(140,199,8),(154,195,6)))); waves([(92,214,28),(130,222,30)])
P('M214 92Q204 140 212 188M226 100Q216 144 222 188',w=8); P('M214 92Q204 140 212 188M226 100Q216 144 222 188',w=5,st='#e8e4d8')
a.cx,a.b=212,190; a.box(-16,16,-12,12,0,20,'#e3d3b0','#c8402f'); win(12.1,-14,14,6,14,3,'#3a4a58'); X,Y=a.p(0,0,38); P(f'M{X+3} {Y-20}L{X-9} {Y}h8L{X-5} {Y+14}L{X+11} {Y-7}h-9z','#ffd23f',1.4)
for x,y in((30,190),(48,200),(34,214),(60,216),(198,222),(220,214)): pine(x,y,.95)
a.save('hydro')

# ---- 机场 ----
a=A(156); ground('#93b87f',-76,76,-60,66); a.T(-76,76,30,56,0,'#5b616b'); 
for x in range(-68,72,18): a.T(x,x+9,42,44,0,'#fff')
for k in(33,37,49,53): a.T(-74,-64,k,k+2,0,'#fff')
a.T(-60,70,-14,26,0,'#a9adb0'); a.box(-64,30,-50,-22,0,20,'#dfe8ee','#f4f7f9'); win(-21.9,-62,28,4,15,12,'#4aa3cf',f=.84); winR(30.1,-48,-24,4,15,3,'#2f7296',f=.84)
P('M%s %sQ%s %s %s %sL%s %sQ%s %s %s %sZ'%(*a.p(-66,-20,20),*a.p(-18,-20,42),*a.p(32,-20,20),*a.p(32,-52,20),*a.p(-18,-52,42),*a.p(-66,-52,20)),'#f4f7f9',1.4)
cyl(56,-40,6,0,62,'#f1efe9'); a.fr(56,-40,60,66,7,7,13,13,'#c9d2da'); a.fr(56,-40,66,77,13,13,15,15,'#4aa3cf'); a.box(40,72,-56,-24,77,81,'#f4f7f9'); X,Y=a.p(56,-40,81); P(f'M{X} {Y}v-13',w=1.8); a.raw(f'<circle cx="{X}" cy="{Y-14}" r="2.4" fill="#ff4b33"/>')
# 起飞的客机（与跑道同向）
a.raw(f'<g transform="translate(120 168) rotate(12) scale(1.12)"><path d="M10-6L46-34L56-34L36-4Z" fill="#c4d0d8" stroke="{INK}" stroke-width="1.4"/><path d="M-52-8L-62-32L-50-32L-34-10Z" fill="#2f7fc0" stroke="{INK}" stroke-width="1.4"/><path d="M-58-8Q-40-14 40-12Q62-10 66 0Q62 8 40 8Q-30 8-58-8Z" fill="#fff" stroke="{INK}" stroke-width="1.6"/><path d="M-52-5Q-20 8 40 8Q62 8 66 0Q30 6-52-5Z" fill="#c4d0d8"/><path d="M52-8q8 1 11 5h-13z" fill="#2b3038"/><path d="M-30-7H42" stroke="#2f5f86" stroke-width="2.6" stroke-dasharray="2.6 3.6" stroke-linecap="butt"/><path d="M4 2L-26 34L-14 35L34 4Z" fill="#e6edf2" stroke="{INK}" stroke-width="1.5"/><path d="M-50-6L-66 6L-58 7L-38-3Z" fill="#e6edf2" stroke="{INK}" stroke-width="1.2"/><ellipse cx="8" cy="18" rx="9" ry="4.6" fill="#8d98a3" stroke="{INK}" stroke-width="1.2"/></g>')
a.save('airport')

# ---- 港口 ----
a=A(154); ground('#2f8fc4',-76,76,-60,66,side='#1f5f86'); a.box(-76,76,-60,-8,0,5,'#b9b7ae','#c9c7be')
random.seed(6); CC=['#d8453a','#2f7fc0','#e8a22e','#3f9a5a','#e6e2d6','#7a5ab0']
for x in range(-68,60,20):
    for y in(-54,-42):
        for z in range(random.randint(1,3)): a.box(x,x+17,y,y+9,5+z*8,13+z*8,random.choice(CC),w=.8)
H='#23456b'  # 货柜船
a.quad([(-66,46,3),(52,46,3),(56,46,18),(-68,46,18)],H,INK,1.4); a.quad([(52,46,3),(66,33,3),(74,33,20),(56,46,18)],shade(H,.7),INK,1.3); a.quad([(-68,46,18),(56,46,18),(74,33,20),(56,20,18),(-68,20,18)],'#8d98a3',INK,1.3); a.L(46.1,-66,52,3,6,'#c8402f')
a.box(-66,-50,22,44,18,48,'#fbfaf4'); win(44.1,-65,-51,38,43,3,'#2e3a48'); winR(-49.9,24,42,38,43,3,'#1d2632'); a.box(-64,-56,28,36,48,58,'#e8a22e')
for x in range(-46,46,18):
    for y in(22,33):
        for z in range(random.randint(2,3)): a.box(x,x+16,y,y+10,18+z*8,26+z*8,random.choice(CC),w=.8)
def crane(x):
    R_='#e0452f'
    for y in(-28,-10): a.box(x-10,x-7.5,y-1.2,y+1.2,5,62,R_,w=.7); a.box(x+7.5,x+10,y-1.2,y+1.2,5,62,R_,w=.7)
    a.box(x-3,x+3,-44,50,62,66,R_,w=.9); a.box(x-10,x+10,-11.5,-8.5,60,64,R_,w=.8); a.box(x-2,x+2,-20,-16,66,88,R_,w=.8)
    line(a.p(x,-18,88),a.p(x,48,66),INK,1.4); line(a.p(x,-18,88),a.p(x,-42,66),INK,1.4); line(a.p(x,30,62),a.p(x,30,46),INK,1); a.box(x-7,x+7,26,34,40,46,'#e8a22e',w=.8)
crane(-22); crane(30)
for x,y in((-60,58),(-20,60),(24,58)): X,Y=a.p(x,y); waves([(X,Y,20)])
a.save('port')
