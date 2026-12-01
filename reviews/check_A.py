"""Independent C→A arithmetic checks; no production imports or model inference.
Run from repository root: python -B reviews/check_A.py
Only writes reviews/C_reviews_A_checks.json. Requires numpy/pandas/scipy/pyarrow.
"""
from pathlib import Path
import json, hashlib, io, zipfile, subprocess, platform, random
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

R=Path(__file__).resolve().parents[1]
def read(p): return pd.read_csv(R/p)
checks={}
def close(name,a,b,tol=2e-8):
    a,b=np.asarray(a,float),np.asarray(b,float)
    assert np.allclose(a,b,atol=tol,rtol=0,equal_nan=True),name
    checks[name]={'n':int(a.size),'max_abs_error':float(np.nanmax(np.abs(a-b))) if np.isfinite(a-b).any() else None}
cols=['search_yoy','model_forecast','posting_change','announcement_share']
f=read('outputs/index/momentum_index.csv'); nb=read('outputs/index/new_brands_2026-10.csv')
brands=read('brands.csv'); candidates=read('new_brands.csv')
assert len(f)==660 and not f.duplicated(['slug','origin_month']).any()
fit=f[f.split.eq('train') & f[cols].notna().all(axis=1)]
assert len(fit)==89 and set(fit.origin_month)=={'2025-10','2025-12','2026-02'}
assert fit.forecast_source_split.eq('out_of_fold').all()
assert not set(fit.slug)&set(candidates.slug)
assert f[f.split.eq('purge')].index_pca.isna().all()
checks['fit_rows_by_origin']=fit.groupby('origin_month').size().to_dict()
loads=read('outputs/index/pca_loadings.csv')
for version,cc in [('index_pca',cols),('index_pca_without_announcement',cols[:3])]:
    x=fit[cc].to_numpy(); mu=x.mean(0); sd=x.std(0); z=(x-mu)/sd
    _,sv,v=np.linalg.svd(z-z.mean(0),full_matrices=False)
    pc=v[0]*(1 if v[0,0]>0 else -1)
    stored=loads[loads.index_version.eq(version)].set_index('component').loc[cc]
    close(version+'_means',mu,stored.training_mean)
    close(version+'_scales',sd,stored.training_scale)
    close(version+'_loadings',pc,stored.pc1_loading)
    close(version+'_variance',[sv[0]**2/(sv**2).sum()],stored.explained_variance_ratio.iloc[:1])
    for label,frame in [('existing',f),('candidates',nb)]:
        zz=(frame[cc].to_numpy()-mu)/sd
        close(version+'_'+label,(zz-z.mean(0))@pc,frame[version])
    if version=='index_pca': close('equal_weight',((f[cc]-mu)/sd).mean(axis=1,skipna=False),f.index_equal_weight)
targets=read('outputs/trends/targets_and_split.csv').set_index(['slug','origin_month'])
pred=read('outputs/models/all_predictions.csv'); pred=pred[pred.split.isin(['out_of_fold','test','future'])].set_index(['slug','origin_month'])
valid=f[f.model_forecast.notna()]
close('forecast_source',valid.model_forecast,[pred.loc[(r.slug,r.origin_month),'y_pred'] for r in valid.itertuples()])
tr=read('outputs/trends/trends_monthly.csv')
with zipfile.ZipFile(R/'Google Trends New Brands.zip') as archive:
    for r in candidates.itertuples():
        t=pd.read_csv(io.BytesIO(archive.read(r.trends_file))).rename(columns={'date':'month','value':'trend_value'})
        t['slug']=r.slug; t['month']=t.month.str[:7]; tr=pd.concat([tr,t],ignore_index=True)
tr=tr[tr.month.ge(tr.valid_from.str[:7])].set_index(['slug','month']).trend_value
activity=pd.concat([read('outputs/instagram/monthly_post_activity.csv'),read('outputs/index/new_brand_activity/monthly_post_activity.csv')]).set_index(['slug','month'])
posts=pd.concat([read('data/instagram/post_engagement.csv'),read('data/instagram/post_engagement_new_brands.csv')])
news=read('data/instagram/caption_news/post_caption_news.csv')
joined=posts[['handle','shortCode','month']].merge(news,on=['handle','shortCode','month'],how='outer',indicator=True,validate='one_to_one')
assert joined._merge.eq('both').all()
mapping=pd.concat([brands,candidates]).set_index('instagram_handle').slug
news['slug']=news.handle.map(mapping)
counts=news.groupby(['slug','month']).apply(lambda g:pd.Series({'den':g.has_caption.eq(1).sum(),'pos':g.loc[g.has_caption.eq(1),'kw_new'].sum()}),include_groups=False)
allrows=pd.concat([f,nb],ignore_index=True)
expected={c:[] for c in ['search_yoy','posting_change','announcement_share']}
for r in allrows.itertuples():
    t=pd.Period(r.origin_month,'M'); recent=[str(t-i) for i in [2,1,0]]; older=[str(t-i) for i in [14,13,12]]
    values=tr.reindex([(r.slug,m) for m in recent+older]).to_numpy()
    expected['search_yoy'].append(np.log1p(values[:3].mean())-np.log1p(values[3:].mean()))
    six=[str(t-i) for i in range(5,-1,-1)]
    a=activity.reindex([(r.slug,m) for m in six]); good=a.coverage_status.eq('observed') & a.month_is_partial.eq(0) & a.n_posts_full.notna()
    expected['posting_change'].append(np.log1p(a.n_posts_full.iloc[3:].sum())-np.log1p(a.n_posts_full.iloc[:3].sum()) if good.all() else np.nan)
    n=counts.reindex([(r.slug,m) for m in recent])
    expected['announcement_share'].append(n.pos.sum()/n.den.sum() if good.iloc[3:].all() and n.den.sum()>0 else np.nan)
for c,v in expected.items(): close(c+'_source_reconstruction',v,allrows[c])
for month,g in f.groupby('origin_month'):
    if g.index_pca.notna().sum()==30:
        g=g.sort_values(['index_pca','slug'],ascending=[False,True]); close('ranks_'+month,g.portfolio_rank,np.arange(1,31))
        assert g.label.tolist()==['green']*9+['amber']*12+['red']*9
    else: assert g.portfolio_rank.isna().all()
assert 'portfolio_rank' not in nb and 'label' not in nb
methods=['index_pca','model_forecast','search_yoy','index_equal_weight','index_pca_without_announcement']
test=f[f.split.eq('test')].sort_values(['slug','origin_month']).reset_index(drop=True)
assert len(test)==90
close('test_targets',test.target_growth,[targets.loc[(r.slug,r.origin_month),'target_growth'] for r in test.itertuples()])
v=read('outputs/index/validation.csv'); names=sorted(test.slug.unique()); draws=np.random.default_rng(2026).integers(0,len(names),(1000,len(names)))
idx={s:np.flatnonzero(test.slug.eq(s)) for s in names}
for scope in ['2026-05','2026-06','2026-07','pooled']:
    boot=[]
    for draw in draws:
        d=test.iloc[np.concatenate([idx[names[i]] for i in draw])]
        if scope!='pooled': d=d[d.origin_month.eq(scope)]
        boot.append([spearmanr(d.target_growth,d[m]).statistic for m in methods])
    boot=np.array(boot); d=test if scope=='pooled' else test[test.origin_month.eq(scope)]
    for j,m in enumerate(methods):
        row=v[v.scope.eq(scope)&v.method.eq(m)].iloc[0]
        close('rho_'+scope+'_'+m,[spearmanr(d.target_growth,d[m]).statistic],[row.spearman])
        close('CI_'+scope+'_'+m,np.percentile(boot[:,j],[2.5,97.5]),[row.ci_low,row.ci_high])
        close('paired_CI_'+scope+'_'+m,np.percentile(boot[:,j]-boot[:,1],[2.5,97.5]),[row.difference_ci_low,row.difference_ci_high])
audit=read('data/instagram/caption_news/audit_news_reviewed.csv'); agree=audit[audit.reviewer_claude.eq(audit.reviewer_chatgpt)]
assert len(audit)==60 and len(agree)==55
checks['caption_binary']={}
for method in ['llm_new','kw_new']:
    y=agree.consensus_new; p=agree[method]; tp=int(((p==1)&(y==1)).sum()); fp=int(((p==1)&(y==0)).sum()); fn=int(((p==0)&(y==1)).sum()); tn=int(((p==0)&(y==0)).sum())
    checks['caption_binary'][method]={'TP':tp,'FP':fp,'FN':fn,'TN':tn,'precision':tp/(tp+fp),'accuracy':(tp+tn)/len(agree)}
    nn=tp+fp; phat=tp/nn; z=1.959963984540054
    center=(phat+z*z/(2*nn))/(1+z*z/nn); rad=z*np.sqrt(phat*(1-phat)/nn+z*z/(4*nn*nn))/(1+z*z/nn)
    checks['caption_binary'][method]['precision_wilson95']=[center-rad,center+rad]
topic=read('data/instagram/caption_topics/audit_llm_review.csv')
assert len(topic)==50 and topic.human_label.isna().all()
checks['caption_topic']={'n':50,'fine_correct':int(topic.predicted.eq(topic.llm_label).sum()),'coarse_correct':int(topic.coarse_pred.eq(topic.coarse_llm).sum())}
for folder,aud in [('caption_topics',topic),('caption_news',audit)]:
    source=read(f'data/instagram/{folder}/post_{folder}.csv')
    meta=json.loads((R/f'data/instagram/{folder}/{folder}_run.json').read_text())
    eligible=source[source.has_caption.eq(1)].to_dict('records')
    picked=random.Random(meta['audit_seed']).sample(eligible,len(aud))
    assert {r['shortCode'] for r in picked}==set(aud.shortCode)
quantiles=read('outputs/trends/chronos_quantiles/growth_quantiles.csv')
for month,g in quantiles.groupby('origin_month'):
    q=g.sort_values(['interval_width','slug'],ascending=[False,True]); expected=set(q.iloc[:10].slug)
    actual=set(f[f.origin_month.eq(month)&f.uncertain.eq(True)].slug); assert actual==expected
seasonal=set(read('outputs/models/seasonal/sign_disagreements_2026-10.csv').slug)
assert set(f[f.seasonal_caution].slug)==seasonal
meta=json.loads((R/'outputs/index/metadata.json').read_text())
checks['source_digest_basis']='Committed Git blobs; Windows working-tree CRLF differs for text files'
for path,digest in meta['input_sha256'].items():
    blob=subprocess.check_output(['git','show','HEAD:'+path],cwd=R)
    assert hashlib.sha256(blob).hexdigest()==digest,path
    raw=(R/path).read_bytes()
    assert raw==blob or raw.replace(b'\r\n',b'\n')==blob.replace(b'\r\n',b'\n'),path
checks['index_input_digests_verified']=len(meta['input_sha256'])
sample=read('outputs/new_brands/images/sample_manifest.csv')
assert len(sample)==280 and not sample.duplicated('image_id').any() and not sample.duplicated(['slug','shortCode']).any()
assert sample.groupby(['slug','month']).size().max()<=10
for file in ['clip_features','yolo_features','ocr_features']:
    data=pd.read_parquet(R/f'outputs/new_brands/images/{file}.parquet'); assert len(data)==280 and set(data.image_id)==set(sample.image_id)
monthly=pd.read_parquet(R/'outputs/new_brands/images/monthly_image_features.parquet')
assert len(monthly)==100 and not monthly.duplicated(['slug','month']).any()
for file in ['clip_features','yolo_features','ocr_features']:
    data=pd.read_parquet(R/f'outputs/new_brands/images/{file}.parquet')
    agg=sample[['image_id','slug','month']].merge(data,on='image_id',validate='one_to_one').groupby(['slug','month'])[list(data.columns.drop('image_id'))].mean()
    stored=monthly.set_index(['slug','month']).reindex(agg.index)
    close('candidate_monthly_'+file,agg.to_numpy(),stored[agg.columns].to_numpy(),tol=2e-6)
checks['candidate_handoff']={'sample_images':len(sample),'monthly_rows':len(monthly),'sample_by_brand':sample.groupby('slug').size().to_dict()}
bundle=json.loads((R/'docs/dashboard/data.js').read_text(encoding='utf8').split('window.BM_DATA = ',1)[1].strip().removesuffix(';'))
for name,rows in bundle.items(): assert rows==json.loads((R/f'outputs/dashboard/{name}.json').read_text(encoding='utf8'))['rows']
watch=read('outputs/index/watchlist_2026-10.csv').set_index('slug')
for row in bundle['watchlist']:
    for c in ['index_pca','model_forecast','search_yoy','posting_change','announcement_share','interval_width']: close('dashboard_'+row['slug']+'_'+c,[row[c]],[round(watch.loc[row['slug'],c],4)])
checks['dashboard_bundle_counts']={k:len(v) for k,v in bundle.items()}
checks['runtime']={'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__}
checks['reviewed_commit']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
(R/'reviews/C_reviews_A_checks.json').write_text(json.dumps(checks,indent=2)+'\n',encoding='utf8')
print(json.dumps({'status':'PASS','checks':len(checks),'fit_rows':len(fit),'test_rows':len(test),'caption':checks['caption_binary']},indent=2))
