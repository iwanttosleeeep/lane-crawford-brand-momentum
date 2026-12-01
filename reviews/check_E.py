"""Independent C->E saved-artifact verifier; no E imports, training or output mutation.
Run from repository root: python -B reviews/check_E.py
Writes only reviews/C_reviews_E_checks.json. Requires numpy/pandas/scipy/pyarrow.
"""
from pathlib import Path
import hashlib, io, json, platform, re, subprocess, zipfile
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/models'
KEY = ['slug', 'origin_month']
evidence = {'commit': subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT, text=True).strip(),
            'python': platform.python_version(), 'numpy': np.__version__, 'pandas': pd.__version__,
            'method': 'Independent formulas; no src/models imports or full-model inference; selected low-dimensional NumPy activity refits.'}
def read(name): return pd.read_csv(OUT / name)
def shift(m,k): return str(pd.Period(m, freq='M')+k)
def close(a,b,tol=1e-10): np.testing.assert_allclose(a,b,atol=tol,rtol=0,equal_nan=True)
def unique(df, keys): assert not df.duplicated(keys).any(), keys
protected = {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
             for d in ('src/models','outputs/models') for p in (ROOT/d).rglob('*') if p.is_file()}
panel = pd.read_parquet(OUT/'panel.parquet'); unique(panel,KEY)
targets = pd.read_csv(ROOT/'outputs/trends/targets_and_split.csv')
joined = panel.merge(targets,on=KEY,validate='one_to_one',suffixes=('','_target'))
assert len(joined)==570
close(joined.target_growth,joined.target_growth_target)
assert (joined.split==joined.split_target).all()
assert panel.split.value_counts().to_dict()=={'train':420,'test':90,'purge':60}
wide = pd.read_csv(ROOT/'outputs/trends/trends_monthly.csv').pivot(index='slug',columns='month',values='trend_value')
images = pd.read_parquet(ROOT/'outputs/images/monthly_image_features.parquet').set_index(['slug','month'])
imagecols = [c for c in panel if re.match(r'clip_\d{3}$|clip_sem_|yolo_|ocr_',c)]
clipcols = sorted(c for c in panel if re.fullmatch(r'clip_\d{3}',c))
assert len(clipcols)==512
max_feature_error = 0.; max_visual_error = 0.
for r in panel.itertuples(index=False):
    s,t=r.slug,r.origin_month
    vals=np.array([wide.loc[s,shift(t,k)] for k in range(-5,4)],float)
    close(r.target_growth,np.log1p(vals[6:9].mean())-np.log1p(vals[3:6].mean()))
    expected=[vals[5],vals[4],vals[3],vals[3:6].mean(),vals[:6].mean(),
              np.log1p(vals[5])-np.log1p(vals[4]),np.log1p(vals[4])-np.log1p(vals[3]),np.log1p(vals[3])-np.log1p(vals[2])]
    close([getattr(r,c) for c in ['lag_0','lag_1','lag_2','roll3','roll6','growth_1','growth_2','growth_3']],expected)
    sub=images.loc[s].reindex([shift(t,-2),shift(t,-1),t]); valid=sub.image_data_available.eq(1)
    assert r.img_months_available==int(valid.sum())
    avg=sub.loc[valid,imagecols].mean().to_numpy(float) if valid.any() else np.full(len(imagecols),np.nan)
    actual=np.array([getattr(r,c) for c in imagecols],float); close(actual,avg)
    if np.isfinite(avg).any(): max_feature_error=max(max_feature_error,float(np.nanmax(np.abs(actual-avg))))
    visual=np.nan
    if valid.iloc[2] and valid.iloc[:2].any():
        cur=sub.iloc[2][clipcols].to_numpy(float); prev=sub.iloc[:2].loc[valid.iloc[:2],clipcols].mean().to_numpy(float)
        if np.linalg.norm(cur)*np.linalg.norm(prev)>0:
            visual=1-np.dot(cur,prev)/(np.linalg.norm(cur)*np.linalg.norm(prev))
    close(r.clip_visual_change,visual)
    if np.isfinite(visual): max_visual_error=max(max_visual_error,abs(r.clip_visual_change-visual))
evidence['panel']={'rows':len(panel),'shape':list(panel.shape),'split_counts':panel.split.value_counts().to_dict(),
 'image_months_available':panel.img_months_available.value_counts().to_dict(), 'visual_change_missing':int(panel.clip_visual_change.isna().sum()),
 'max_image_mean_error':max_feature_error,'max_visual_change_error':max_visual_error,'all_targets_trends_and_image_windows_checked':True}

pred=read('test_predictions.csv'); unique(pred,KEY+['model'])
reference=pd.read_csv(ROOT/'outputs/trends/baseline_predictions.csv')
reference=reference.query("training_window == 'matched_history' and model == 'ridge'")
ref=reference[KEY+['y_pred']].rename(columns={'y_pred':'y_base'})
comparison=read('model_comparison.csv').set_index('model')
def metrics(frame, table):
    results={}
    for model,g in frame.groupby('model'):
        j=g.merge(panel[KEY+['target_growth']].query("origin_month >= '2026-05'"),on=KEY,validate='one_to_one')
        assert len(g)==len(j)==90; close(j.y_true,j.target_growth)
        mae=float(np.mean(np.abs(g.y_pred-g.y_true))); sd=float(np.std(g.y_pred))
        close(round(mae,4),table.loc[model,'test_mae']); close(round(sd,4),table.loc[model,'pred_sd'])
        ranks={}
        if g.y_pred.std()>1e-14:
            for month,h in g.groupby('origin_month'):
                ranks[month]=float(spearmanr(h.y_true,h.y_pred).statistic)
                close(round(ranks[month],3),table.loc[model,'spearman_'+month])
        results[model]={'mae':mae,'pred_sd':sd,'monthly_spearman':ranks,'n':len(g)}
    return results
evidence['core_metrics']=metrics(pred,comparison)
close(pred.query("model == 'mean_only'").y_pred,panel.query("split == 'train'").target_growth.mean())
evidence['baseline_max_prediction_error']=float(np.max(np.abs(pred.query("model == 'trends_only'").merge(ref,on=KEY).eval('y_pred-y_base'))))
assert evidence['baseline_max_prediction_error']<1e-9
def bootstrap(frame, baseline, saved):
    records={}
    for model,g in frame.groupby('model'):
        j=g.merge(baseline,on=KEY,validate='one_to_one')
        assert len(j)==90 and j.slug.nunique()==30
        delta=(j.y_pred-j.y_true).abs()-(j.y_base-j.y_true).abs()
        d=pd.DataFrame({'slug':j.slug,'delta':delta}).groupby('slug').delta.mean().sort_index().to_numpy()
        draws=np.random.default_rng(2026).integers(0,30,size=(1000,30))
        vals=d[draws].mean(axis=1)
        identical=bool(np.max(np.abs(j.y_pred-j.y_base))<1e-9)
        obs=float(delta.mean())
        if identical: vals[:]=0.; obs=0.
        lo,hi=np.percentile(vals,[2.5,97.5])
        for col,value,n in [('observed_mae_difference',obs,6),('boot_ci_low',lo,6),('boot_ci_high',hi,6),('share_draws_with_positive_difference',float(np.mean(vals>0)),3)]:
            if col in saved: close(round(float(value),n),saved.loc[model,col])
        assert bool(saved.loc[model,'interval_contains_zero'])==bool(lo<=0<=hi)
        records[model]={'observed':obs,'ci_low':float(lo),'ci_high':float(hi)}
    return records
evidence['bootstrap']=bootstrap(pred.query("model != 'mean_only'"),ref,read('mae_difference_bootstrap.csv').set_index('model'))
grid=read('cv_grid.csv'); unique(grid,['arm','n_pca','alpha'])
winners={}
for model,g in grid.groupby('arm',sort=False):
    assert len(g)==(6 if model in ['trends_only','trends_semantic'] else 36)
    best=g.loc[g.cv_mae.idxmin()]
    close(best.alpha,comparison.loc[model,'alpha']); close(best.n_pca,comparison.loc[model,'pca_components'])
    close(round(best.cv_mae,4),comparison.loc[model,'cv_mae'])
    winners[model]={'alpha':float(best.alpha),'pca':int(best.n_pca),'cv_mae':float(best.cv_mae)}
evidence['cv_saved_grid_winners']=winners
evidence['cv_folds']=[]
for v in ['2025-10','2025-12','2026-02']:
    tr=panel[(panel.split=='train')&(panel.origin_month.map(lambda u:shift(u,3))<=v)]
    evidence['cv_folds'].append({'validation':v,'n_train':len(tr),'latest_training_origin':tr.origin_month.max(),'n_validation':int(panel.origin_month.eq(v).sum())})

allp=read('all_predictions.csv'); unique(allp,KEY+['model']); assert len(allp)==510
assert allp.split.value_counts().to_dict()=={'rolling_retrospective':240,'out_of_fold':90,'test':90,'future':90}
for r in allp.itertuples():
    if r.split=='test': continue  # fixed 420 train rows; column deliberately NA in source
    n=int((panel.origin_month.map(lambda u:shift(u,3))<=r.origin_month).sum())
    assert r.n_train_rows==n
future=read('future_forecasts.csv'); unique(future,['slug','forecast_origin','model']); assert len(future)==90
assert future.groupby('forecast_origin').n_train_rows.first().to_dict()=={'2026-08':510,'2026-09':540,'2026-10':570}
watch=read('watchlist.csv'); latest=future.query("forecast_origin == '2026-10'").sort_values('predicted_growth')
assert set(watch.query("rank_side == 'rising'").slug)==set(latest.tail(10).slug)
assert set(watch.query("rank_side == 'declining'").slug)==set(latest.head(10).slug)
evidence['prediction_coverage']=allp.split.value_counts().to_dict()
evidence['figure2_hidden_observations']={m:int(((g.y_true.abs()>.9)|(g.y_pred.abs()>.9)).sum()) for m,g in pred.groupby('model')}
evidence['figure2_target_range']=[float(pred.y_true.min()),float(pred.y_true.max())]

nb=read('new_brand_multimodal_predictions.csv'); unique(nb,['slug','forecast_origin','model'])
registry=pd.read_csv(ROOT/'new_brands.csv'); assert not set(registry.slug)&set(panel.slug)
with zipfile.ZipFile(ROOT/'Google Trends New Brands.zip') as z:
    series={r.slug:pd.read_csv(io.BytesIO(z.read(r.trends_file))) for r in registry.itertuples()}
    series={s:d.assign(month=pd.to_datetime(d.date).dt.strftime('%Y-%m')).set_index('month').value for s,d in series.items()}
def truth(s,t):
    d=series[s]; need=[shift(t,k) for k in [-2,-1,0,1,2,3]]
    if not all(m in d.index and np.isfinite(d[m]) for m in need): return np.nan
    return np.log1p(d[need[3:]].mean())-np.log1p(d[need[:3]].mean())
for r in nb.itertuples(): close(r.y_true,truth(r.slug,r.forecast_origin))
nbmetrics=read('new_brand_multimodal_metrics.csv').set_index('model')
evidence['candidate_mae']={}
for m,g in nb[nb.y_true.notna()].groupby('model'):
    assert len(g)==12; mae=float((g.y_pred-g.y_true).abs().mean()); close(mae,nbmetrics.loc[m,'mae'])
    close(g.abs_error,(g.y_pred-g.y_true).abs()); evidence['candidate_mae'][m]=mae
assert len(nb)==112 and nb.y_true.notna().sum()==84
assert (nb.query("fit == 'matched_420'").n_train_rows==420).all()
assert (nb.query("fit == 'updated_oct'").n_train_rows==570).all()
nbold=read('new_brand_predictions.csv')
for r in nbold.itertuples(): close(r.y_true,truth(r.slug,r.forecast_origin))
oldbt=read('new_brand_backtest.csv'); oldmetrics=read('new_brand_backtest_metrics.csv').set_index('brand_name')
for brand,g in oldbt.groupby('brand_name'): close((g.y_pred-g.y_true).abs().mean(),oldmetrics.loc[brand,'mae'])
evidence['candidate_trends_only_rolling_backtest_mae']=float((oldbt.y_pred-oldbt.y_true).abs().mean())

season=read('seasonal/test_predictions_seasonal.csv')
evidence['seasonal_metrics']=metrics(season,read('seasonal/model_comparison.csv').set_index('model'))
evidence['seasonal_bootstrap']=bootstrap(season, pred.query("model == 'trends_only'")[KEY+['y_pred']].rename(columns={'y_pred':'y_base'}),read('seasonal/mae_difference_bootstrap.csv').set_index('model'))
sf=read('seasonal/seasonal_features.csv'); unique(sf,KEY); assert len(sf)==660
for r in sf.itertuples():
    d=wide.loc[r.slug]; prev=[shift(r.origin_month,k) for k in [-14,-13,-12]]; nxt=[shift(r.origin_month,k) for k in [-11,-10,-9]]
    expected=np.log1p(d[nxt].mean())-np.log1p(d[prev].mean())
    close(r.seasonal_growth,expected); assert r.latest_source_month==shift(r.origin_month,-9)
season_grid=read('seasonal/cv_grid.csv'); evidence['seasonal_saved_grid_winner']=season_grid.loc[season_grid.cv_mae.idxmin()].to_dict()
def ridge(train, target, valid, alpha):
    x=train.to_numpy(float); z=valid.to_numpy(float); median=np.nanmedian(x,axis=0)
    x=np.where(np.isnan(x),median,x); z=np.where(np.isnan(z),median,z)
    mean=x.mean(axis=0); sd=x.std(axis=0); sd[sd==0]=1
    x=(x-mean)/sd; z=(z-mean)/sd; y=target.to_numpy(float)
    return z@np.linalg.solve(x.T@x+alpha*np.eye(x.shape[1]),x.T@(y-y.mean()))+y.mean()
trendcols=['lag_0','lag_1','lag_2','roll3','roll6','growth_1','growth_2','growth_3']
activity=pd.read_csv(ROOT/'outputs/instagram/monthly_post_activity.csv')
activity=activity[activity.coverage_status.eq('observed')].set_index(['slug','month'])
pacols=['n_posts_full','n_video_posts','share_video_posts','n_collab_posts','mean_hashtags']
pa=pd.DataFrame([activity.loc[r.slug].reindex([shift(r.origin_month,k) for k in [-2,-1,0]])[pacols].mean().to_dict() for r in panel.itertuples()])
x=pd.concat([panel[trendcols].reset_index(drop=True),pa],axis=1)
pa_grid=read('post_activity_cv_grid.csv'); pa_results=[]
for a in [.1,1.,10.,100.,1000.,10000.]:
    fold=[]
    for v in ['2025-10','2025-12','2026-02']:
        tr=panel.split.eq('train') & panel.origin_month.le(shift(v,-3)); va=panel.origin_month.eq(v)
        fold.append(float(np.mean(np.abs(ridge(x[tr],panel.loc[tr,'target_growth'],x[va],a)-panel.loc[va,'target_growth']))))
    score=float(np.mean(fold)); close(round(score,4),pa_grid.loc[pa_grid.alpha.eq(a),'cv_mae'].iloc[0]); pa_results.append((score,a))
_,alpha=min(pa_results); tr=panel.split.eq('train'); te=panel.split.eq('test')
prediction=ridge(x[tr],panel.loc[tr,'target_growth'],x[te],alpha)
pa_summary=read('post_activity_sensitivity.csv').iloc[0]
close(alpha,pa_summary.alpha); mae=float(np.abs(prediction-panel.loc[te,'target_growth']).mean())
close(round(mae,4),pa_summary.test_mae)
for month in ['2026-05','2026-06','2026-07']:
    mask=panel.loc[te,'origin_month'].eq(month)
    close(round(float(spearmanr(prediction[mask],panel.loc[te,'target_growth'][mask]).statistic),3),pa_summary['spearman_'+month])
evidence['activity_independent_numpy_refit']={'alpha':alpha,'mae':mae,'cv_grid':pa_results,'features':pacols,'observed_coverage_only':True}
evidence['protected_files_unchanged']=all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in protected.items())
assert evidence['protected_files_unchanged']; evidence['input_sha256']=protected
(ROOT/'reviews/C_reviews_E_checks.json').write_text(json.dumps(evidence,indent=2,default=str)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in evidence.items() if k!='input_sha256'},indent=2,default=str))
