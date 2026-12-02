"""Selected independent small Ridge refits; no E code imports or frozen output writes."""
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TREND = ['lag_0','lag_1','lag_2','roll3','roll6','growth_1','growth_2','growth_3']

def ridge_predict(train, target, valid, alpha):
    x, z = train.to_numpy(float).copy(), valid.to_numpy(float).copy()
    medians = np.nanmedian(x, axis=0)
    x = np.where(np.isnan(x), medians, x)
    z = np.where(np.isnan(z), medians, z)
    mean, scale = x.mean(axis=0), x.std(axis=0)
    scale[scale == 0] = 1
    x, z = (x - mean) / scale, (z - mean) / scale
    y = target.to_numpy(float)
    coefficient = np.linalg.solve(x.T @ x + alpha * np.eye(x.shape[1]), x.T @ (y - y.mean()))
    return z @ coefficient + y.mean()

def main():
    panel = pd.read_parquet(ROOT/'outputs/models/panel.parquet')
    pred = pd.read_csv(ROOT/'outputs/models/test_predictions.csv')
    comparison = pd.read_csv(ROOT/'outputs/models/model_comparison.csv').set_index('model')
    train, test = panel.loc[panel.split=='train'], panel.loc[panel.split=='test']
    report = {}
    for arm, cols in [('trends_only',TREND), ('trends_semantic',TREND+sorted(c for c in panel if c.startswith('clip_sem_'))+['clip_visual_change'])]:
        alpha = float(comparison.loc[arm,'alpha'])
        expected = ridge_predict(train[cols], train.target_growth, test[cols], alpha)
        original = test[['slug','origin_month']].merge(pred.loc[pred.model==arm],on=['slug','origin_month'],validate='one_to_one')
        error = float(np.max(np.abs(expected-original.y_pred)))
        assert error < 1e-8, (arm,error)
        folds=[]
        for validation in ['2025-10','2025-12','2026-02']:
            cutoff = str(pd.Period(validation,'M') - 3)
            tr = train.loc[train.origin_month <= cutoff]
            va = train.loc[train.origin_month == validation]
            fitted = ridge_predict(tr[cols],tr.target_growth,va[cols],alpha)
            folds.append(dict(validation=validation,latest_train=cutoff,train_rows=len(tr),validation_rows=len(va),mae=float(np.abs(fitted-va.target_growth).mean())))
        grid = pd.read_csv(ROOT/'outputs/models/cv_grid.csv')
        saved = grid.loc[(grid.arm==arm)&(grid.alpha==alpha)].iloc[0]
        cv_error = abs(np.mean([f['mae'] for f in folds])-saved.cv_mae)
        assert cv_error < 1e-8
        report[arm]=dict(alpha=alpha,heldout_rows=len(expected),max_prediction_error=error,folds=folds,cv_mae_error=float(cv_error))
    wide=pd.read_csv(ROOT/'outputs/trends/trends_monthly.csv').pivot(index='slug',columns='month',values='trend_value')
    def features(slug,t):
        v=[float(wide.loc[slug,str(pd.Period(t,'M')-i)]) for i in range(6)]
        return dict(zip(TREND,[*v[:3],np.mean(v[:3]),np.mean(v),np.log1p(v[0])-np.log1p(v[1]),np.log1p(v[1])-np.log1p(v[2]),np.log1p(v[2])-np.log1p(v[3])]))
    future=pd.read_csv(ROOT/'outputs/models/future_forecasts.csv')
    forecasts=[]
    for origin,g in future.groupby('forecast_origin'):
        cutoff=str(pd.Period(origin,'M')-3)
        tr=panel.loc[panel.origin_month<=cutoff]
        x=pd.DataFrame([features(slug,origin) for slug in g.slug])
        expected=ridge_predict(tr[TREND],tr.target_growth,x,100)
        error=float(np.max(np.abs(expected-g.predicted_growth)))
        assert error<1e-8 and (g.n_train_rows==len(tr)).all()
        forecasts.append(dict(origin=origin,latest_train=cutoff,train_rows=len(tr),max_prediction_error=error))
    report['future']=forecasts
    report['method']='Independent NumPy median imputation, population scaling, closed-form Ridge with intercept; selected arms only'
    (ROOT/'reviews/C_reviews_E_refit_checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))

if __name__=='__main__':
    main()
