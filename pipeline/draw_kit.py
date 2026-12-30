# 画选举图上的区标识（年龄、所得、票仓），圆徽章加字带。用法：python -I pipeline/draw_kit.py [输出目录]
import os,sys
OUT=sys.argv[1] if len(sys.argv)>1 else os.path.join(os.path.dirname(os.path.abspath(__file__)),'../web/art/kit'); I='#241a1c'
def s(w=3,c=I): return f'stroke="{c}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"'
CAP=f'''<path d="M40 52v22q24 14 48 0V52z" fill="#2b3550" {s()}/><path d="M66 60q14-1 22-5v19q-9 5-22 6z" fill="#1c2438"/><path d="M64 24L112 45 64 66 16 45z" fill="#3e4c72" {s()}/><path d="M64 29L100 45 64 60z" fill="#5a6b98" opacity=".6"/>
<path d="M64 45L98 53V72" fill="none" {s(7)}/><path d="M64 45L98 53V72" fill="none" {s(3.5,'#ffd23f')}/><path d="M93 71h10l3 17H90z" fill="#ffd23f" {s(2.5)}/><ellipse cx="64" cy="45" rx="5" ry="3" fill="#ffd23f" {s(2)}/>'''
BAG=f'''<path d="M49 36v-7q0-6 6-6h18q6 0 6 6v7" fill="none" {s(10)}/><path d="M49 36v-7q0-6 6-6h18q6 0 6 6v7" fill="none" stroke="#7a3f1c" stroke-width="5"/><rect x="26" y="35" width="76" height="50" rx="8" fill="#a85a28" {s()}/>
<path d="M27.5 43q0-6.500 7-6.500h59q7 0 7 6.500v11q-36 14-73 0z" fill="#cf7a3c" {s()}/><path d="M34 42h26" {s(4,'#f2ab70')}/><rect x="56" y="52" width="16" height="15" rx="3" fill="#ffd23f" {s()}/><circle cx="64" cy="59" r="2.5" fill="{I}"/>'''
hook='M54 86V46Q54 28 68 28T82 44V48'
CANE=f'<g transform="rotate(12 64 58)"><path d="{hook}" fill="none" {s(16)}/><path d="{hook}" fill="none" {s(10,"#b8682e")}/><path d="M52 74V46Q53 32 64 29" fill="none" {s(3,"#eda866")}/><path d="M54 80v6" {s(16)}/><path d="M54 80v6" {s(10,"#5a6272")}/></g>'
def coin(x,y): return f'<path d="M{x-19} {y}v7a19 8 0 0 0 38 0v-7z" fill="#c98a1b" {s(2.5)}/><ellipse cx="{x}" cy="{y}" rx="19" ry="8" fill="#ffd257" {s(2.5)}/><ellipse cx="{x}" cy="{y}" rx="11" ry="4" fill="#f2b632"/>'
COINS=[[(64,64)],[(44,68),(84,68)],[(44,74),(84,74),(64,54)],[(42,74),(86,74),(42,60),(86,60)],[(40,60),(88,60),(40,48),(88,48),(64,74)]]
def fort(c,d,big):
    flag=lambda x,y:f'<path d="M{x} {y}v-24" {s()}/><path d="M{x} {y-24}l20 6-20 7z" fill="{c}" {s(2.5)}/>'
    cren=lambda x,w,y,n:''.join(f'<rect x="{x+i*w/n:.1f}" y="{y-6}" width="{w/n*.58:.1f}" height="8" fill="#d9d4c7" {s(2.5)}/>' for i in range(n))
    tower=lambda x,y,w,h:cren(x-2,w+6,y,3)+f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#c9c3b4" {s()}/><rect x="{x+w*.62:.1f}" y="{y}" width="{w*.38:.1f}" height="{h}" fill="#8f897b"/><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" {s()}/>'
    slit=lambda x,y:f'<rect x="{x}" y="{y}" width="7" height="13" rx="3.500" fill="{I}"/>'
    if not big: return f'<g transform="translate(13 12) scale(.78)">{flag(64,42)}{tower(44,48,40,64)}<path d="M54 112V98a9 9 0 0 1 18 0v14z" fill="{d}" {s()}/>{slit(56,63)}</g>'
    return f'<g transform="translate(18 16) scale(.72)">{flag(64,30)}{tower(48,34,32,60)}{flag(22,50)}{tower(10,54,26,56)}{tower(92,54,26,56)}{cren(34,62,76,5)}<rect x="34" y="76" width="60" height="36" fill="#d9d4c7" {s()}/><path d="M53 112V96a11 11 0 0 1 22 0v16z" fill="{d}" {s()}/><path d="M42 84h12M74 86h12M80 98h10M38 100h9" {s(2.5,"#a49d8d")}/>{slit(59,46)}{slit(17,68)}{slit(98,68)}</g>'
def sword(flip,c): return f'<g transform="translate({128 if flip else 0} 0) scale({-1 if flip else 1} 1) rotate(45 64 62)"><path d="M57 78V14l7-12 7 12v64z" fill="#e8edf3" {s()}/><path d="M64 6v72h7V14z" fill="#9fabb8"/><path d="M57 78V14l7-12 7 12v64z" fill="none" {s()}/><rect x="44" y="76" width="40" height="9" rx="4" fill="#ffd257" {s()}/><rect x="58" y="85" width="12" height="20" fill="{c}" {s()}/><circle cx="64" cy="110" r="7" fill="#ffd257" {s()}/></g>'
SLATE=('#8fa3bd','#4b5f7c','#27354a'); BLUE=('#8cc0fb','#338ced','#14508f'); GREEN=('#6fdc80','#0aa322','#04601a')
KIT={'young':(('#ff9a8a','#ef4444','#9b1c1c'),'青年',CAP),'middle':(('#ffe08a','#f5a800','#8a5300'),'中年',BAG),'old':(('#e3caf7','#9a6bc9','#532c7a'),'老年',CANE),
    **{f'coin{i+1}':(SLATE,t,''.join(coin(*p) for p in COINS[i])) for i,t in enumerate(('低','偏低','中等','偏高','高'))},
    'blue3':(BLUE,'铁票',fort('#338ced','#1c5ca6',1)),'blue2':(BLUE,'偏蓝',fort('#338ced','#1c5ca6',0)),'green3':(GREEN,'铁票',fort('#0aac23','#066b16',1)),'green2':(GREEN,'偏绿',fort('#0aac23','#066b16',0)),
    'battle':(('#fff1df','#e9d3b4','#5a3a22'),'拉锯',f'<g transform="translate(11 6) scale(.83)">{sword(0,"#338ced")}{sword(1,"#0aac23")}</g>')}
# 山地原住民乡的角标：只有右上角一块圆牌，其余透明，直接叠在别的徽章上
os.makedirs(OUT,exist_ok=True)
open(f'{OUT}/native.svg','w',encoding='utf-8').write(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="-4 -4 136 136" width="256" height="256"><circle cx="106" cy="21" r="22.5" fill="#f4ead2" {s(4)}/><text x="106" y="31.5" font-size="29" font-weight="900" text-anchor="middle" fill="{I}" font-family="PingFang SC,PingFang TC,Microsoft YaHei,Microsoft JhengHei,Noto Sans CJK SC,Noto Sans SC,sans-serif">原</text></svg>
''')
# 翻盘：左上一角是原来的颜色，其余和字带是这次的颜色，金圈加闪电
BOLT=f'<path d="M72 14L36 60h20L46 90 92 44H70L84 14z" fill="#ffd23f" {s(4)}/><path d="M73 21L47 54h16" fill="none" {s(3.5,"#fff4c4")}/>'
FLIP={'flipgreen':(BLUE,GREEN,'翻绿'),'flipblue':(GREEN,BLUE,'翻蓝')}
for name,(old,new,label) in FLIP.items():
    open(f'{OUT}/{name}.svg','w',encoding='utf-8').write(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="-4 -4 136 136" width="256" height="256"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset=".34" stop-color="{old[1]}"/><stop offset=".34" stop-color="{new[1]}"/></linearGradient></defs>
<ellipse cx="65" cy="122" rx="38" ry="5" fill="#0005"/><circle cx="64" cy="62" r="56" fill="{I}"/><circle cx="64" cy="62" r="49.5" fill="url(#g)" stroke="#ffd23f" stroke-width="8"/><circle cx="64" cy="62" r="45" fill="none" {s(2)}/>
{BOLT}
<path d="M16 93h96l-7 13 7 13H16l7-13z" fill="{new[2]}" {s(2.5)}/><text x="64" y="113.5" font-size="21" font-weight="800" text-anchor="middle" fill="#fff" font-family="PingFang SC,PingFang TC,Microsoft YaHei,Microsoft JhengHei,Noto Sans CJK SC,Noto Sans SC,sans-serif">{label}</text></svg>
''')
for name,((a,b,d),label,art) in KIT.items():
    open(f'{OUT}/{name}.svg','w',encoding='utf-8').write(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="-4 -4 136 136" width="256" height="256"><defs><radialGradient id="g" cx=".5" cy=".3" r=".8"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></radialGradient></defs>
<ellipse cx="65" cy="122" rx="38" ry="5" fill="#0005"/><circle cx="64" cy="62" r="54" fill="{d}" {s(2.5)}/><circle cx="64" cy="62" r="49" fill="url(#g)" stroke="#fff" stroke-width="4.5"/>
{art}
<path d="M16 93h96l-7 13 7 13H16l7-13z" fill="{d}" {s(2.5)}/><text x="64" y="113.5" font-size="21" font-weight="800" text-anchor="middle" fill="#fff" font-family="PingFang SC,PingFang TC,Microsoft YaHei,Microsoft JhengHei,Noto Sans CJK SC,Noto Sans SC,sans-serif">{label}</text></svg>
''')
