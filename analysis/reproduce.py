#!/usr/bin/env python3
"""Offline replay of the public, text-free LAK27 data for v7, v8.1, v8.2 and v8.3."""
from pathlib import Path
from collections import Counter, defaultdict
import argparse, csv, json, statistics, random, re, hashlib
ROOT=Path(__file__).resolve().parents[1]
VARS=['C5_measure_type','C5_open','C5_auth','C5_rev','C7_open','C7_auth','C7_rev','C1','C2','C3','C4','C6']
def read(p):
    with (ROOT/p).open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def write(p,fields,rows):
    with p.open('w',encoding='utf-8',newline='') as f: w=csv.writer(f);w.writerow(fields);w.writerows(rows)
def counts(values): return dict(sorted(Counter(x if x not in ('',None) else 'MISSING_SOURCE_CELL' for x in values).items()))
def raw_code(x):
    if x in (None,''):return None
    t=str(x).strip().lower();return {'tak':'yes','nie':'no','n/d':'n/a'}.get(t,t)
def norm(x,v,merge):
    x=raw_code(x);return 'none/not reported' if merge and v.endswith('_rev') and x in ('none','not reported') else x
def agreement(a,b,ids,merge):
    for v in VARS:
        pairs=[(norm(a[i][v],v,merge),norm(b[i][v],v,merge)) for i in ids];n=len(pairs)
        complete=[(x,y) for x,y in pairs if x is not None and y is not None];m=sum(x==y for x,y in complete);nn=len(complete)
        cx=Counter(x for x,y in complete);cy=Counter(y for x,y in complete);pe=sum(cx[k]*cy[k] for k in cx)/nn**2 if nn else None
        yield v,m,n,m/n,nn,m/nn if nn else None,((m/nn-pe)/(1-pe)) if nn and pe<1 else None
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--coding',choices=['v7','v8.1','v8.2','v8.3'],default='v8.3');p.add_argument('--out',type=Path);p.add_argument('--figures',action='store_true');p.add_argument('--abstract-dir',type=Path,help='Optional authorized local original jla.json and lak.json snapshots; checks exact abstract hashes and reruns the regex.');a=p.parse_args()
    out=a.out or ROOT/'results'/('final' if a.coding=='v8.3' else 'historical_'+a.coding);out.mkdir(parents=True,exist_ok=True)
    codepath='coding/primary_coding_final.csv' if a.coding=='v8.3' else 'historical/primary_coding_'+a.coding+'.csv'
    primary=read(codepath);P={r['record_id']:r for r in primary};ids=sorted(P);assert len(ids)==31
    D={m:{r['record_id']:r for r in read('model_coding/'+m+'_codes.csv')} for m in ['gpt','gemini']};assert all(set(d)==set(ids) for d in D.values())
    records=read('corpus/records.csv');assert [int(r['order']) for r in records]==list(range(1,909));assert len({r['record_key'] for r in records})==908
    hits=[r['record_key'] for r in records if r['filter_hit']=='1'];rejects=[r['record_key'] for r in records if r['filter_hit']=='0'];assert len(hits)==56 and len(rejects)==852
    cand=read('coding/screening_decisions.csv');ctrl=read('coding/control_sample.csv');key=lambda r:r['doi_or_url'].strip().lower();assert set(hits)==set(map(key,cand));assert set(random.Random(20260828).sample(rejects,100))==set(map(key,ctrl));assert {r['record_id'] for r in cand if r['stage2_final']=='include'}==set(ids)
    if a.abstract_dir:
        import sys
        sys.path.insert(0,str(ROOT/'corpus'));import korpus
        private=korpus.dedupe(korpus._load_many([str(a.abstract_dir/f) for f in ['jla.json','lak.json']]))
        rx=re.compile('|'.join(korpus.CLAIM_TERMS),re.I);assert len(private)==len(records)
        for r,q in zip(records,private):
            assert r['record_key']==str(q.get('doi') or q.get('url') or '').strip().lower()
            assert r['abstract_sha256']==hashlib.sha256((q.get('abstract') or '').encode('utf-8')).hexdigest(),r['record_key']
            assert int(r['filter_hit'])==int(bool(rx.search(f"{q.get('title','')} {q.get('abstract','')}"))),r['record_key']
    attrib={v:sum(raw_code(P[i][v if v not in ('C5','C7','C8') else v+'_attribution'])=='yes' for i in ids) for v in ['C1','C2','C3','C4','C5','C6','C7','C8']}
    audit=read('coding/data_layer_audit.csv');sample=[r['record_id'] for r in audit if r['sampled']=='tak'];neg=[r['record_id'] for r in audit if r['C1_raw']==r['C2_raw']=='nie'];assert set(random.Random(20260920).sample(neg,8))==set(sample)
    changed=[(r['record_id'],v,r[v+'_raw'],r[v+'_manual']) for r in audit if r['sampled']=='tak' for v in ['C1','C2'] if r[v+'_manual'] and r[v+'_raw']!=r[v+'_manual']]
    lead=read('human_validation/lead_author_verification.csv');adj=read('human_validation/shared_disagreement_adjudication.csv');human=read('human_validation/disagreement_classification.csv');early=read('historical/early_notebook_triage.csv')
    s={'source_coding':codepath,'n_articles':len(ids),'filter':{'post_deduplication_records':len(records),'hits':len(hits),'rejects':len(rejects),'missing_abstracts_at_harvest':sum(r['abstract_present']=='0' for r in records),'candidate_identifiers_match':True,'control_identifiers_match':True,'actual_regex_replayed':bool(a.abstract_dir)},'screening_stage_1':counts(r['stage1_final'] for r in cand),'screening_stage_2':counts(r['stage2_final'] for r in cand),'control':{'sample_n':len(ctrl),'decisions':counts(r['decision'] for r in ctrl),'exact_two_sided_95_upper_for_0_of_50':1-0.025**(1/50)},'primary_counts':{v:counts(P[i][v] for i in ids) for v in VARS[:7]},'attribution_yes':attrib,'C1_C2_audit':{'seed':20260920,'sample_identifiers_match':True,'eligible_articles_both_raw_negative':len(neg),'sampled_articles':sample,'manual_decisions':sum(bool(r[v+'_manual']) for r in audit if r['sampled']=='tak' for v in ['C1','C2']),'changed_cells':changed,'articles_changed':len({r[0] for r in changed})},'C7_authority_present_but_binary_no':[i for i in ids if P[i]['C7_auth'] not in ('','NOT REPORTED') and P[i]['C7_attribution']!='tak'],'missing_primary_cells':[(i,v) for i in ids for v in VARS if not P[i][v]],'reversal_by_commitment':{v:[i for i in ids if P[i][v]=='REVERSED'] for v in ['C5_rev','C7_rev']},'agreement':{}}
    agr=[]
    for name,l,r in [('GPT_vs_primary',D['gpt'],P),('Gemini_vs_primary',D['gemini'],P),('GPT_vs_Gemini',D['gpt'],D['gemini'])]:
        for merge in [False,True]:
            x=list(agreement(l,r,ids,merge));label='merged_reversal' if merge else 'raw_labels';m=sum(z[1] for z in x);n=sum(z[2] for z in x);s['agreement'][name+'_'+label]={'matches':m,'denominator':n,'proportion':m/n};agr.extend((name,label,*z) for z in x)
    write(out/'agreement_by_variable.csv',['comparison','label_policy','variable','matches','all_articles','exact_agreement_all','complete_pairs','complete_pair_agreement','complete_pair_kappa'],agr)
    write(out/'primary_codes.csv',list(primary[0]),[list(r.values()) for r in primary]);write(out/'screening_decisions.csv',list(cand[0]),[list(r.values()) for r in cand])
    write(out/'attribution_counts.csv',['commitment','yes','n_articles'],[(v,attrib[v],len(ids)) for v in sorted(attrib)])
    write(out/'openness_counts.csv',['commitment','category','count'],[(v,c,n) for v in ['C5_open','C7_open'] for c,n in s['primary_counts'][v].items()]);write(out/'success_measure_counts.csv',['category','count'],s['primary_counts']['C5_measure_type'].items())
    s['lead_author_verification']=counts(r['verdict'] for r in lead);s['shared_model_disagreement_adjudication']=counts(r['historical_adjudication'] for r in adj);s['human_disagreement_classification']=counts(r['classification'] for r in human);s['early_notebook_triage']=counts(r['verdict'] for r in early)
    current=[]
    for r in adj:
        i,v,initial,verdict=[r[k] for k in ['record_id','variable','original_primary','historical_adjudication']];final=P[i][v];disp='ambiguous' if verdict=='niejednoznaczne' else 'models' if raw_code(final)==raw_code(D['gpt'][i][v])==raw_code(D['gemini'][i][v]) and raw_code(final)!=raw_code(initial) else 'primary';current.append((i,v,initial,final,verdict,disp))
    s['shared_disagreement_current_disposition']=counts(r[-1] for r in current);write(out/'shared_disagreement_disposition.csv',['record_id','variable','original_primary','selected_primary','historical_adjudication','current_disposition'],current)
    s['model_metadata']={m:{'n':len(d),'model_reported':sorted({r['model_reported'] for r in d.values()}),'effort':sorted({r['effort'] for r in d.values()}),'pdf_engine':sorted({r['pdf_engine'] for r in d.values()}),'median_prompt_tokens':statistics.median(int(r['prompt_tokens']) for r in d.values()),'max_prompt_tokens':max(int(r['prompt_tokens']) for r in d.values())} for m,d in D.items()}
    s['stored_rounded_quote_shares']={m:{'n_articles_with_share':len(vals),'mean_per_article':statistics.mean(vals)} for m,d in D.items() for vals in [[float(r['stored_rounded_quote_share']) for r in d.values() if r['stored_rounded_quote_share']]]}
    # Reaggregate saved overlap scores. Without the source passages this is not a new text-matching audit.
    q=read('historical/quote_match_v7.csv');s['archived_quote_match_reaggregation']={}
    for m in D:
        shares=defaultdict(list)
        for r in q:
            if r['model']==m:shares[r['record_id']].append(r['meets_0.9_threshold']=='True')
        vals=[x for v in shares.values() for x in v];s['archived_quote_match_reaggregation'][m]={'mean_per_article':statistics.mean(sum(v)/len(v) for v in shares.values()),'pooled_share':sum(vals)/len(vals),'items':len(vals)}
    # Exact expected aggregate label matches, independently calculated from released rows.
    expected={'v7':(146,132,261),'v8.1':(147,133,261),'v8.2':(157,135,261),'v8.3':(159,136,261)}[a.coding]
    assert tuple(s['agreement'][m+'_raw_labels']['matches'] for m in ['GPT_vs_primary','Gemini_vs_primary','GPT_vs_Gemini'])==expected
    if a.coding in ('v8.2', 'v8.3'):
        assert attrib=={'C1':3,'C2':4,'C3':20,'C4':4,'C5':23,'C6':19,'C7':17,'C8':1};assert not s['missing_primary_cells'];assert s['primary_counts']['C5_measure_type']=={'ADMINISTRATIVE':3,'ASSESSMENT':4,'BEHAVIOURAL':5,'ILO':4,'NONE':3,'NOT REPORTED':7,'SELF-REPORT':5};assert tuple(s['agreement'][m+'_merged_reversal']['matches'] for m in ['GPT_vs_primary','Gemini_vs_primary','GPT_vs_Gemini'])==({'v8.2': (191,163,270), 'v8.3': (195,166,270)}[a.coding]);assert s['shared_disagreement_current_disposition']=={'primary':19,'models':1,'ambiguous':1}
    if a.coding == 'v8.3':
        assert s['reversal_by_commitment'] == {'C5_rev': [], 'C7_rev': []}
    (out/'summary.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    if a.figures:
        import matplotlib
        matplotlib.use('Agg');import matplotlib.pyplot as plt
        fd=out/'figures';fd.mkdir(exist_ok=True)
        def bar(name,labels,values,xlabel,horizontal=False):
            fig,ax=plt.subplots(figsize=(8,4.4));bars=(ax.barh(labels,values) if horizontal else ax.bar(labels,values));ax.bar_label(bars);ax.set_xlabel(xlabel) if horizontal else ax.set_ylabel(xlabel);ax.invert_yaxis() if horizontal else ax.tick_params(axis='x',labelrotation=25);fig.tight_layout();fig.savefig(fd/(name+'.png'),dpi=180);plt.close(fig)
        ats=sorted((v,n) for v,n in attrib.items() if v!='C8');bar('attribution',[v for v,n in ats],[n for v,n in ats],'Articles (n = 31)',True)
        d=s['primary_counts']['C5_measure_type'];bar('success_measure',list(d),list(d.values()),'Articles (n = 31)')
        bar('agreement',['GPT vs primary','Gemini vs primary','GPT vs Gemini'],[round(s['agreement'][m+'_raw_labels']['proportion']*100,1) for m in ['GPT_vs_primary','Gemini_vs_primary','GPT_vs_Gemini']],'Exact agreement (%)',True)
    print('PASS',a.coding,expected,'; public filter membership and control replay verified; regex replay:',bool(a.abstract_dir))
if __name__=='__main__':main()
