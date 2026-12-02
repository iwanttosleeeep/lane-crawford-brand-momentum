"""Independent saved-path/diagnostic/narrative checks; no source analysis imports."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT=Path(__file__).resolve().parents[1]

def main():
    folder=ROOT/'outputs/trends/chronos_quantiles'
    paths=np.load(folder/'sample_paths.npz',allow_pickle=False)
    table=pd.read_csv(folder/'growth_quantiles.csv')
    assert len(table)==180 and paths['raw_gt'].shape==(180,100,3)
    assert table.slug.tolist()==paths['slugs'].tolist() and table.origin_month.tolist()==paths['origins'].tolist()
    trends=pd.read_csv(ROOT/'outputs/trends/trends_monthly.csv').pivot(index='slug',columns='month',values='trend_value')
    for row in table.itertuples():
        months=[str(pd.Period(row.origin_month,'M')-i) for i in range(3)]
        assert abs(float(trends.loc[row.slug,months].mean())-row.past_three_month_mean)<1e-8
        assert row.context_last<=row.origin_month
    assert np.array_equal(np.clip(paths['raw_gt'],0,100),paths['clipped_gt'])
    growth=np.log1p(paths['clipped_gt'].astype(float).mean(axis=2))-np.log1p(paths['past_means'][:,None])
    growth_error=float(np.abs(growth-paths['growth']).max())
    assert growth_error<1e-6
    quantiles=np.quantile(paths['growth'],[.1,.5,.9],axis=1).T
    quantile_error=float(np.abs(quantiles-table[['q10','q50','q90']].to_numpy()).max())
    assert quantile_error<1e-9
    assert np.allclose(table.q90-table.q10,table.interval_width,atol=1e-9)
    targets=pd.read_csv(ROOT/'outputs/trends/targets_and_split.csv')
    observed=table[table.split=='test'].merge(targets[['slug','origin_month','target_growth']],on=['slug','origin_month'],validate='one_to_one')
    assert len(observed)==90 and np.allclose(observed.y_true,observed.target_growth,atol=1e-9)
    covered=(observed.y_true>=observed.q10)&(observed.y_true<=observed.q90)
    calibration=pd.read_csv(folder/'calibration.csv').set_index('scope')
    for scope,group in [('all_test',observed),*list(observed.groupby('origin_month'))]:
        hit=(group.y_true>=group.q10)&(group.y_true<=group.q90)
        assert int(hit.sum())==calibration.loc[scope,'covered_rows']
        assert abs(float(hit.mean())-calibration.loc[scope,'empirical_coverage'])<1e-9
        assert abs(float(np.abs(group.q50-group.y_true).mean())-calibration.loc[scope,'q50_mae'])<1e-9
        rho=spearmanr(group.interval_width,np.abs(group.q50-group.y_true)).statistic
        assert abs(rho-calibration.loc[scope,'width_abs_error_spearman'])<1e-9
    shift_dir=ROOT/'outputs/trends/level_shift_check'
    results=pd.read_csv(shift_dir/'results.csv')
    verdicts=pd.read_csv(shift_dir/'verdicts.csv').set_index('slug')
    topic_checks=[]
    for slug,group in results.groupby('slug'):
        for row in group.itertuples():
            if row.series=='stored_topic':
                raw=pd.read_csv(ROOT/'outputs/trends/trends_monthly.csv')
                series=raw[raw.slug==slug].set_index('month').trend_value
            else:
                raw=pd.read_csv(shift_dir/'series'/f'{slug}__{row.series}.csv')
                series=raw.loc[raw.complete_month & (raw.month<='2026-10')].set_index('month').value
            before=[f'2025-{m:02d}' for m in [8,9,10]]
            after=[f'2026-{m:02d}' for m in [8,9,10]]
            reading=float(np.log1p(series.loc[after].mean())-np.log1p(series.loc[before].mean()))
            assert abs(reading-row.search_vs_last_year_2026_10)<1e-9
            for column,months in [('mean_before',row.before_months),('mean_after',row.after_months),('mean_persistence_window',row.persistence_months)]:
                assert abs(float(series.loc[months.split(',')].mean())-getattr(row,column))<1e-8
        topic=float(group.loc[group.series=='topic','search_vs_last_year_2026_10'].iloc[0])
        eligible=group.loc[group.eligible_query & group.available]
        confirmed=eligible.loc[(np.sign(eligible.search_vs_last_year_2026_10)==np.sign(topic))&(eligible.search_vs_last_year_2026_10.abs()>=abs(topic)/2)]
        assert confirmed.empty and verdicts.loc[slug,'verdict']=='shift not confirmed in query data'
        topic_checks.append(dict(slug=slug,eligible_queries=len(eligible),confirmed=False))
    text=(ROOT/'docs/dashboard/data.js').read_text(encoding='utf-8')
    bundle=json.loads(text.split('window.BM_DATA = ',1)[1].strip().removesuffix(';'))
    watch=pd.DataFrame(bundle['watchlist'])
    counts=watch.quadrant.value_counts().to_dict()
    assert counts=={'Peak risk':11,'Rebound candidate':8,'Cooling':7,'Sustained':4}
    validation=pd.read_csv(ROOT/'outputs/index/validation.csv')
    pooled=validation[validation.scope=='pooled'].set_index('method')
    seasonal=ROOT/'outputs/models/seasonal'
    seasonal_features=pd.read_csv(seasonal/'seasonal_features.csv')
    for row in seasonal_features.itertuples():
        old=[str(pd.Period(row.origin_month,'M')-k) for k in [14,13,12]]
        recent=[str(pd.Period(row.origin_month,'M')-k) for k in [11,10,9]]
        expected=float(np.log1p(trends.loc[row.slug,recent].mean())-np.log1p(trends.loc[row.slug,old].mean()))
        assert abs(expected-row.seasonal_growth)<1e-9 and row.latest_source_month<=row.origin_month
    seasonal_pred=pd.read_csv(seasonal/'test_predictions_seasonal.csv')
    comparison=pd.read_csv(seasonal/'model_comparison.csv').set_index('model')
    bootstrap=pd.read_csv(seasonal/'mae_difference_bootstrap.csv').set_index('model')
    baseline=pd.read_csv(ROOT/'outputs/models/test_predictions.csv')
    baseline=baseline.loc[baseline.model=='trends_only',['slug','origin_month','y_pred']].rename(columns={'y_pred':'base'})
    seasonal_metrics={}
    for model,group in seasonal_pred.groupby('model'):
        group=group.merge(baseline,on=['slug','origin_month'],validate='one_to_one')
        assert len(group)==90
        mae=float(np.abs(group.y_true-group.y_pred).mean())
        assert abs(round(mae,4)-comparison.loc[model,'test_mae'])<1e-10
        group['loss_difference']=np.abs(group.y_true-group.y_pred)-np.abs(group.y_true-group.base)
        losses=group.groupby('slug').loss_difference.mean().sort_index().to_numpy()
        draw=np.random.default_rng(2026).integers(0,30,size=(1000,30))
        low,high=np.percentile(losses[draw].mean(axis=1),[2.5,97.5])
        assert abs(round(low,6)-bootstrap.loc[model,'boot_ci_low'])<1e-10
        assert abs(round(high,6)-bootstrap.loc[model,'boot_ci_high'])<1e-10
        seasonal_metrics[model]=dict(mae=mae,ci_low=float(low),ci_high=float(high))
    report=dict(chronos=dict(paths=180,samples_per_path=100,months_per_path=3,max_growth_reconstruction_error=growth_error,
                            max_quantile_reconstruction_error=quantile_error,test_rows=90,covered=int(covered.sum()),
                            coverage=float(covered.mean()),q50_mae=float(np.abs(observed.q50-observed.y_true).mean())),
                topic_query_checks=topic_checks,watchlist_counts=counts,
                seasonal_feature_rows=len(seasonal_features),seasonal_metrics=seasonal_metrics,
                attribution={k:pooled.loc[k,['spearman','ci_low','ci_high']].to_dict() for k in ['index_pca','search_yoy','model_forecast']},
                dashboard_has_topic_quality_field=any('topic' in field for field in watch.columns))
    (ROOT/'reviews/C_reviews_A_supplement_checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))

if __name__=='__main__':
    main()
