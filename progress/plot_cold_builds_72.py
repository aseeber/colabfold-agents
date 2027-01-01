#!/usr/bin/env python3
"""Draw Batch 72 build times from cold-builds-72.csv using Python's standard library."""
import csv
from html import escape
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
HERE=Path(__file__).resolve().parent

def figure():
    pairs={}
    with (HERE/'cold-builds-72.csv').open(newline='') as stream:
        for row in csv.DictReader(stream):
            key=row['arch'],row['program']
            label=row['run'],row['order']
            parts=pairs.setdefault(key,{})
            assert label not in parts and row['cpus']=='16'
            parts[label]=row
    rows={}
    metrics=('wall_s','compiler_cpu_s')
    for arch in ('sm_75','sm_90a'):
        programs=['cf-af3','cf-af2','cf-ef2']
        if arch=='sm_90a':programs.extend(['cf-msap','cf-rfd4p','cf-bioemu2','cf-plm'])
        for program in programs:
            samples=pairs[arch,program]
            for order,expected in (('AB',['n824','n832']),('BA',['n832','n824'])):
                assert [run for run,o in samples if o==order]==expected
            assert len(samples)==4
            row=rows[arch,program]={}
            for name,tag in [('base','n824'),('new','n832')]:
                for field in metrics:
                    arms=[Decimal(samples[tag,order][field]) for order in ('AB','BA')]
                    assert all(v.is_finite() and v>0 for v in arms)
                    row[name+'_'+field]=sum(arms)/2
        rows[arch,'Total']={k:sum(rows[arch,p][k] for p in programs) for k in row}
    assert len(pairs)==10
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="956" viewBox="0 0 1200 956" role="img" aria-labelledby="title desc">',
       '<title id="title">Batch 72 cold builds on 16 CPUs</title>',
       '<desc id="desc">Three T4 programs take 227 seconds in total, down from 390. Seven H100 programs take 620.5 seconds, down from 659.5. The chart shows both elapsed time and compiler CPU use. The two targets cover different sets of programs.</desc>',
       '<rect width="1200" height="956" fill="#fafbf9"/>',
       '<g font-family="Inter, Arial, DejaVu Sans, sans-serif" style="font-variant-numeric:tabular-nums">']
    ink,muted,green,rust='#112a3c','#455c6d','#006c5e','#a23b17'
    def rect(x,y,w,h,fill):
        s.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h}" fill="{fill}"/>')
    def txt(x,y,a,size=18,color=ink,weight=400,right=False):
        anchor='end' if right else 'start'
        s.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{color}" font-weight="{weight}">{escape(str(a))}</text>')
    def fmt(n):
        rounded=n.quantize(Decimal('0.1'),rounding=ROUND_HALF_UP)
        return f'{rounded:,.1f}'.removesuffix('.0')
    txt(36,43,'COLABFOLD CUDA     /     FASTER     /     BATCH 72',16,green,700)
    txt(36,96,'Clean build times on 16 CPUs',39,ink,700)
    txt(36,134,'Batch 71 (n824)  →  Batch 72 (n832)     ·     Mean of both build orders',21,muted)
    def display(architecture,title,programs,y):
        rect(35,y-28,1130,43,'#e2ebec')
        txt(49,y+1,title,21,ink,700)
        txt(648,y,'Elapsed seconds',18,ink,700,True)
        txt(1145,y,'Compiler CPU seconds',18,ink,700,True)
        for i,program in enumerate(programs+['Total']):
            r=rows[architecture,program]
            total=program=='Total'
            yy=y+46+46*i
            weight=700 if total else 400
            if total:rect(35,yy-29,1130,43,'#ecf4ef')
            elif i%2==0:rect(35,yy-29,1130,43,'#ffffff')
            txt(49,yy,program,19,ink,weight)
            for end,field in ((648,'wall_s'),(1145,'compiler_cpu_s')):
                a,b=(r[k+'_'+field] for k in ('base','new'))
                d=float(100*(b/a-1))
                assert -55<=d<=5
                txt(end-268,yy,f'{fmt(a)} → {fmt(b)}',18,ink,weight,True)
                x=end-117
                width=abs(d)*2.4
                rect(x-132,yy-13,144,11,'#e4eaec')
                rect(x-width if d<0 else x,yy-13,width,11,green if d<=0 else rust)
                rect(x,yy-19,1,23,muted)
                txt(end,yy,f'{d:+.1f}%'.replace('-','−'),18,green if d<=0 else rust,700,True)
    display('sm_75','T4   ·   sm_75',['cf-af3','cf-af2','cf-ef2'],196)
    display('sm_90a','H100   ·   sm_90a',['cf-af3','cf-af2','cf-ef2','cf-msap','cf-rfd4p','cf-bioemu2','cf-plm'],457)
    txt(36,887,'Bars show elapsed or CPU time change from −55% to +5%. Negative values mean a faster build.',18,muted)
    txt(36,921,'Each total sums the programs shown for that target. The two targets cover different sets of programs.',18,muted)
    return '\n'.join(s+['</g></svg>',''])

if __name__=='__main__':
    (HERE/'cold-builds-72.svg').write_text(figure(),encoding='utf8')
