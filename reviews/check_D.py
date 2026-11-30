"""Independent C -> D audit. Does not import D code or overwrite submitted outputs."""
from pathlib import Path
import argparse
import hashlib
import json
import platform
import subprocess
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--images-root', type=Path, required=True)
    args = parser.parse_args()
    d = ROOT / 'outputs/images'
    s = pd.read_csv(d/'sample_manifest.csv', dtype=str, keep_default_na=False)
    b = pd.read_csv(ROOT/'brands.csv', dtype=str)
    cov = pd.read_csv(d/'sample_coverage.csv')
    m = pd.read_parquet(d/'monthly_image_features.parquet').set_index(['slug','month']).sort_index()
    tables = {name:pd.read_parquet(d/f'{name}_features.parquet').set_index('image_id') for name in ('clip','yolo','ocr')}
    assert len(s)==5863 and s.image_id.is_unique and (s.image_id==s.file).all()
    assert not s.duplicated(['slug','month','shortCode']).any()
    assert (s.handle==s.slug.map(b.set_index('slug').instagram_handle)).all()
    ts = pd.to_datetime(s.timestamp, utc=True)
    assert (ts.dt.strftime('%Y-%m')==s.month).all()
    keys = pd.MultiIndex.from_product([sorted(b.slug),pd.period_range('2024-11','2026-11',freq='M').astype(str)],names=['slug','month'])
    assert m.index.is_unique and set(m.index)==set(keys) and len(m)==750
    assert s.groupby(['slug','month']).size().max()<=10
    evidence = dict(python=platform.python_version(), pandas=pd.__version__,numpy=np.__version__,
                    revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip())
    evidence['d_owned_changes_since_pr5'] = subprocess.check_output(['git','diff','--name-only','b86d30350a1464e1ba9e64486fd402f44274d3b5','HEAD','--','src/images','src/instagram','outputs/images','outputs/instagram'],cwd=ROOT,text=True).splitlines()
    assert not evidence['d_owned_changes_since_pr5']
    feature_cols=[]
    for name,t in tables.items():
        assert t.index.is_unique and set(t.index)==set(s.image_id)
        assert all(pd.api.types.is_numeric_dtype(t[c]) for c in t)
        assert np.isfinite(t.to_numpy(float)).all()
        feature_cols+=list(t)
    assert len(tables['clip'].columns)==520 and sum(c.startswith('clip_sem_') for c in tables['clip'])==8
    assert len(tables['yolo'].columns)==81
    y=tables['yolo']; assert (y.drop(columns='yolo_n_detections').sum(axis=1)==y.yolo_n_detections).all()
    o=tables['ocr']
    assert set(o)=={'ocr_has_text','ocr_n_regions','ocr_n_chars','ocr_has_brand_mention','ocr_n_regions_all','ocr_text_area_share'}
    assert o[['ocr_has_text','ocr_has_brand_mention']].isin([0,1]).all().all()
    counts=o[['ocr_n_regions','ocr_n_chars','ocr_n_regions_all']].to_numpy(float)
    assert (counts>=0).all() and (counts%1==0).all()
    assert (o.ocr_has_text==(o.ocr_n_regions>0)).all() and (o.ocr_has_brand_mention<=o.ocr_has_text).all()
    assert (o.ocr_n_regions<=o.ocr_n_regions_all).all() and ((o.ocr_n_regions==0)==(o.ocr_n_chars==0)).all()
    assert o.ocr_text_area_share.between(0,1).all()
    max_error=0.; compared=0
    for k,group in s.groupby(['slug','month']):
        row=m.loc[k]; assert row.n_images==len(group)
        for name,t in tables.items():
            assert row[f'n_images_{name}']==len(group) and row[f'{name}_available']==1
            want=t.loc[group.image_id].to_numpy(dtype=np.float64).mean(axis=0)
            got=row[list(t)].to_numpy(dtype=np.float64)
            error=float(np.abs(got-want).max()); max_error=max(max_error,error); compared+=len(t.columns)
            assert np.allclose(got,want,rtol=0,atol=1e-12),(k,name,error)
        assert row.image_data_available==1
        times=pd.to_datetime(group.timestamp,utc=True)
        assert row.first_image_timestamp==times.min().strftime('%Y-%m-%dT%H:%M:%SZ')
        assert row.last_image_timestamp==times.max().strftime('%Y-%m-%dT%H:%M:%SZ')
    empty=m[m.n_images==0]
    assert empty[feature_cols].isna().all().all()
    assert (empty[['image_data_available','clip_available','yolo_available','ocr_available','n_images_clip','n_images_yolo','n_images_ocr']]==0).all().all()
    assert empty[['first_image_timestamp','last_image_timestamp']].isna().all().all()
    assert m[feature_cols].isna().sum().eq(len(empty)).all()
    assert (m.month_is_partial==(m.index.get_level_values('month')=='2026-11')).all()
    coverage=cov.set_index(['slug','month']).sort_index()
    for out,source in [('n_images','selected_images'),('source_valid_images','valid_images'),('source_eligible_posts','eligible_posts')]:
        assert (m[out]==coverage[source]).all()
    av=pd.read_csv(d/'origin_image_availability.csv').set_index(['slug','origin_month'])
    assert av.index.is_unique and len(av)==570
    for slug in b.slug:
        for origin in pd.period_range('2025-01','2026-07',freq='M'):
            window=[str(origin-i) for i in (2,1,0)]
            rows=m.loc[[(slug,x) for x in window]]; a=av.loc[(slug,str(origin))]
            assert a.current_month_available==int(rows.n_images.iloc[-1]>0)
            assert a.months_with_images_t2_t==sum(rows.n_images>0)
            assert a.n_images_t2_t==rows.n_images.sum()
            latest=pd.to_datetime(rows.last_image_timestamp,utc=True).max()
            assert (pd.isna(latest) and pd.isna(a.latest_image_timestamp_t2_t)) or latest==pd.Timestamp(a.latest_image_timestamp_t2_t)
            assert a.all_images_published_by_origin_end and (pd.isna(latest) or latest<pd.Timestamp(str(origin+1)+'-01',tz='UTC'))
    evidence['image_aggregation']=dict(sample_rows=len(s),grid_rows=len(m),features=len(feature_cols),valid_months=len(m)-len(empty),empty_months=[list(k) for k in empty.index],numeric_cells_compared=compared,max_absolute_error=max_error,origin_rows=len(av),complete_origin_windows=int((av.months_with_images_t2_t==3).sum()),ocr_totals={c:float(o[c].sum()) for c in o})
    evidence['ocr_dtypes']={c:str(o[c].dtype) for c in o}
    # Independent source-image byte checks; manifest metadata is not assumed correct.
    manifest_path=args.images_root/'manifest_trudon.csv'
    raw=pd.read_csv(manifest_path,dtype=str,keep_default_na=False)
    selected=raw[raw.file.isin(s.file)].drop_duplicates('file').set_index('file')
    assert set(selected.index)==set(s.file)
    for c in ('handle','shortCode','slide','month'):
        assert (s[c].to_numpy()==selected.loc[s.file,c].to_numpy()).all(),c
    assert (pd.to_datetime(selected.loc[s.file,'timestamp'],utc=True).to_numpy()==ts.to_numpy()).all()
    def check_image(file):
        p=args.images_root/file
        return p.is_file() and sha(p)==selected.loc[file,'sha256']
    with ThreadPoolExecutor(max_workers=8) as pool:
        matches=sum(pool.map(check_image,s.file))
    assert matches==len(s)
    evidence['raw_image_hashes']=dict(manifest_rows=len(raw),manifest_sha256=sha(manifest_path),checked=len(s),matched=matches)
    # Post activity: regenerate every statistic from post rows, independently of D code.
    posts=pd.read_csv(ROOT/'data/instagram/post_engagement.csv')
    posts['slug']=posts.handle.map(b.set_index('instagram_handle').slug)
    assert posts.slug.notna().all() and not posts.duplicated(['slug','shortCode']).any()
    pts=pd.to_datetime(posts.timestamp,utc=True)
    assert (pts.dt.strftime('%Y-%m')==posts.month).all() and pts.max()<pd.Timestamp('2026-11-23',tz='UTC')
    activity=pd.read_csv(ROOT/'outputs/instagram/monthly_post_activity.csv').set_index(['slug','month']).sort_index()
    assert activity.index.is_unique and set(activity.index)==set(keys)
    first=posts.groupby('slug').month.min(); aerr={}
    for key,row in activity.iterrows():
        slug,month=key; q=posts[(posts.slug==slug)&(posts.month==month)]
        assert row.month_is_partial==int(month=='2026-11')
        if not len(q):
            assert row.drop(['coverage_status','month_is_partial']).isna().all()
            assert row.coverage_status==('before_first_observed_post' if month<first[slug] else 'no_post_in_export_unverified')
            continue
        assert row.coverage_status==('observed_partial_month' if month=='2026-11' else 'observed')
        want=dict(n_posts_full=len(q),n_video_posts=sum(q.type=='Video'),n_collab_posts=q.is_collab.sum(),
                  share_video_posts=float((q.type=='Video').mean()),mean_hashtags=q.n_hashtags.mean(),
                  n_posts_like_observed=q.likes.count(),n_posts_comment_observed=q.comments.count(),
                  mean_likes_observed=q.likes.mean(),median_likes_observed=q.likes.median(),
                  mean_log1p_likes_observed=np.log1p(q.likes).mean(),mean_comments_observed=q.comments.mean(),median_comments_observed=q.comments.median())
        for c,v in want.items():
            # D's CSV is deliberately serialized with six significant digits.
            rounded=float(format(v,'.6g'))
            assert np.isclose(row[c],rounded,rtol=1e-14,atol=1e-14,equal_nan=True),(key,c,row[c],v)
            aerr[c]=max(aerr.get(c,0),abs(float(row[c])-float(v)))
        times=pd.to_datetime(q.timestamp,utc=True)
        assert row.first_post_timestamp==times.min().strftime('%Y-%m-%dT%H:%M:%SZ') and row.last_post_timestamp==times.max().strftime('%Y-%m-%dT%H:%M:%SZ')
    postkeys=set(zip(posts.slug,posts.shortCode))
    evidence['activity']=dict(posts=len(posts),rows=len(activity),observed_months=int(activity.n_posts_full.notna().sum()),missing_likes=int(posts.likes.isna().sum()),sample_posts_in_export=sum((r.slug,r.shortCode) in postkeys for r in s.itertuples()),coverage_status=activity.coverage_status.value_counts().to_dict(),max_csv_rounding_error=aerr)
    paths=['brands.csv','outputs/images/sample_manifest.csv','outputs/images/sample_coverage.csv',*[f'outputs/images/{n}_features.parquet' for n in tables],'outputs/images/monthly_image_features.parquet','outputs/images/origin_image_availability.csv','data/instagram/post_engagement.csv','outputs/instagram/monthly_post_activity.csv','src/images/extract_ocr.py','src/images/build_monthly_features.py','src/images/verify_ocr.py','src/instagram/build_post_activity.py']
    evidence['sha256']={p:sha(ROOT/p) for p in paths}
    # Windows Git may materialize tracked text with CRLF. Preserve disk hashes,
    # but compare the generated LF output identity with its actual Git blob.
    origin_path='outputs/images/origin_image_availability.csv'
    disk=(ROOT/origin_path).read_bytes()
    blob=subprocess.check_output(['git','show','HEAD:'+origin_path],cwd=ROOT)
    canonical=hashlib.sha256(disk.replace(b'\r\n',b'\n')).hexdigest()
    integration=json.loads((d/'integration_checks.json').read_text())
    assert canonical==hashlib.sha256(blob).hexdigest()==integration['outputs'][origin_path]
    evidence['origin_csv_line_endings']=dict(checkout_crlf_lines=disk.count(b'\r\n'),canonical_lf_sha256=canonical,git_blob_sha256=hashlib.sha256(blob).hexdigest(),matches_recorded_integration_output=True)
    run=json.loads((d/'ocr_run.json').read_text())
    assert run['sample_sha256']==sha(d/'sample_manifest.csv') and run['brands_sha256']==sha(ROOT/'brands.csv') and run['output_sha256']==sha(d/'ocr_features.parquet')
    evidence['all_assertions_passed']=True
    out=ROOT/'reviews/C_reviews_D_checks.json'
    out.write_text(json.dumps(evidence,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(evidence,indent=2))

if __name__=='__main__':
    main()
