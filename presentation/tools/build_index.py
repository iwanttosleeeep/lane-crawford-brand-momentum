import json,re,pathlib,sys
P=pathlib.Path(sys.argv[1]); d=json.load(open(P/'deck.json')); css=(P/'deck.css').read_text()
parts=[]
for i,id in enumerate(d['order'],1):
    h=(P/'slides'/f'{id}.html').read_text().replace('../dashboard_scatter.png','dashboard_scatter.png')
    m=re.search(r'<aside>([\s\S]*?)</aside>',h); note=m.group(1).strip() if m else ''
    h=re.sub(r'<aside>[\s\S]*?</aside>\n?','',h)
    parts.append(f'<div class="frame"><div class="stage">{h}</div></div>\n<div class="notes"><b>{i:02d} · {id}</b> — {note}</div>')
html=f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Brand Momentum Presentation</title>
<!-- Generated from presentation/deck.css + presentation/slides/*.html by build step; edit those, not this file. -->
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600;700&family=DM+Sans:wght@400;500;700&display=swap" rel="stylesheet">
<style>
*{{margin:0;box-sizing:border-box}} html{{background:#E7E3DC}} body{{counter-reset:page;padding:24px 16px;max-width:1280px;margin:0 auto}}
.frame{{width:100%;aspect-ratio:16/9;overflow:hidden;position:relative;margin-top:24px;box-shadow:0 2px 12px rgba(0,0,0,.12)}}
.stage{{width:1920px;height:1080px;transform-origin:0 0;position:absolute;left:0;top:0}}
section{{width:1920px;height:1080px;overflow:hidden}}
.notes{{font:15px/1.5 'DM Sans',Arial,sans-serif;color:#4A4F59;padding:12px 4px 8px}}
x-shape{{display:block;clip-path:polygon(0 30%,70% 30%,70% 0,100% 50%,70% 100%,70% 70%,0 70%)}}
{css}
@media print{{@page{{size:1920px 1080px;margin:0}} html{{background:none}} body{{padding:0;max-width:none}} .notes{{display:none}} .frame{{width:1920px;height:1080px;margin:0;box-shadow:none;break-after:page;aspect-ratio:auto}} .stage{{transform:none!important}} .rise,.grow{{animation:none!important}}}}
</style></head><body>
{chr(10).join(parts)}
<script>function fit(){{document.querySelectorAll('.frame').forEach(f=>{{f.querySelector('.stage').style.transform='scale('+f.clientWidth/1920+')'}})}}addEventListener('resize',fit);fit();</script>
</body></html>'''
(P/'index.html').write_text(html)
