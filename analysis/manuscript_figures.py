#!/usr/bin/env python3
"""Regenerate V1.24 manuscript charts from final replay results."""
from pathlib import Path
import argparse, json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--results',type=Path,default=Path(__file__).resolve().parents[1]/'results'/'final')
args=parser.parse_args()
fd=args.results/'figures'; fd.mkdir(parents=True,exist_ok=True)
s=json.loads((args.results/'summary.json').read_text())
n=s['n_articles']; a=s['attribution_yes']; d=s['primary_counts']['C5_measure_type']
plt.rcParams.update({'font.size':10.5,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':1,'font.family':'DejaVu Sans','xtick.major.size':4,'ytick.major.size':4,'savefig.dpi':240})
keys=['C1','C2','C4','C7','C3','C6','C5']
labels=['C1  Event schema,\ngranularity','C2  Instrumentation\npoints','C4  Unit of\nanalysis','C7  Authority\nand veto','C3  Construct\noperationalisation','C6  Interface recipient\nand timing','C5  Measure of\nsuccess']
fig,ax=plt.subplots(figsize=(7.1,3.55))
bars=ax.barh(labels,[a[k] for k in keys],color=['#882c2c','#882c2c','#ad602d','#c9a126','#6c8f5d','#6c8f5d','#3d6c42'],height=.62)
ax.invert_yaxis();ax.set_xlim(0,33);ax.set_xticks(range(0,31,5));ax.axvline(n,color='#777777',linestyle=':',lw=1);ax.xaxis.grid(True,alpha=.27);ax.set_xlabel(f'Articles coded as reporting who decided, or when (n = {n})',fontsize=10);ax.bar_label(bars,padding=4,fontsize=11);ax.tick_params(axis='y',labelsize=9.4);fig.tight_layout(pad=.5);fig.savefig(fd/'fig_reporting.png',bbox_inches='tight',pad_inches=.08);plt.close(fig)
labels=['ILO\n(intended learning\noutcome)','Assessment','Administrative','Behavioural','Self-report','None /\nnot reported'];vals=[d[k] for k in ['ILO','ASSESSMENT','ADMINISTRATIVE','BEHAVIOURAL','SELF-REPORT']]+[d['NONE']+d['NOT REPORTED']];assert sum(vals)==n
fig,ax=plt.subplots(figsize=(7.3,3.2));bars=ax.bar(labels,vals,color=['#3d6c42','#6c8f5d','#be793e','#c9a126','#9194a6','#aeb3bb'],width=.66);ax.set_ylim(0,16);ax.set_yticks(range(0,17,2));ax.set_ylabel(f'Articles (n = {n})');ax.yaxis.grid(True,alpha=.27);ax.bar_label(bars,padding=3,fontsize=11);ax.tick_params(axis='x',labelsize=9);fig.tight_layout(pad=.5);fig.savefig(fd/'fig_c5_proxy.png',bbox_inches='tight',pad_inches=.08);plt.close(fig)

# Supplementary timing figure, same data and styling as the earlier helper.
b=s; d=b['primary_counts']; n=b['n_articles']
plt.rcdefaults()
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':160})
fig,ax=plt.subplots(figsize=(7.1,3.1)); colors=['#447c83','#d39a45','#b4b4b4','#e4e4e4']; left=[0,0]
for key,color in zip(['OPEN','FIXED','AMBIGUOUS','NOT REPORTED'],colors):
 vals=[d['C5_open'].get(key,0),d['C7_open'].get(key,0)]; bars=ax.barh(['C5 Success measure','C7 Governance / veto'],vals,left=left,label=key.title(),color=color,edgecolor='white'); ax.bar_label(bars,label_type='center',labels=[str(x) for x in vals],color='#151515'); left=[l+x for l,x in zip(left,vals)]
assert left==[n,n]; ax.invert_yaxis(); ax.set_xlim(0,n); ax.set_xlabel(f'Articles (n = {n})'); ax.legend(loc='upper center',bbox_to_anchor=(.5,-.32),ncol=2,frameon=False); fig.tight_layout(); fig.savefig(fd/'fig_openness.png',dpi=220,bbox_inches='tight'); plt.close(fig)
