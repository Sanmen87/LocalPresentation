"""Offline contact sheet/report from actual saved images; no inference or edits."""
import base64,html,json,os
from pathlib import Path
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'test-results/qwen-image21-xpu'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def main():
 cases=load(Path(__file__).with_name('prompts.json'));cards=[];metrics=[];sheet=Image.new('RGB',(960,10*516),'#e9edf2');draw=ImageDraw.Draw(sheet)
 for i,case in enumerate(cases):
  row=[];pair=dict(id=case['id'],criteria=case['criteria'],prompt=case['prompt'])
  for j,provider in enumerate(['sdxl','qwen']):
   folder=OUT/provider/(case['id'] if provider=='sdxl' else f'{case["id"]}-768x768-s{2026120600+i}')
   image=next(iter(folder.glob('image.*')),None);report=folder/'report.json';entry=load(report) if report.exists() else None
   draw.text((j*480+12,i*516+8),provider.upper()+' / '+case['id'],fill='#14212b')
   if image:
    im=Image.open(image).convert('RGBA');im.thumbnail((456,456));tile=Image.new('RGBA',im.size,'#ffffff');tile.alpha_composite(im);sheet.paste(tile.convert('RGB'),(j*480+12,i*516+40))
    data='data:image/'+('png' if image.suffix=='.png' else 'jpeg')+';base64,'+base64.b64encode(image.read_bytes()).decode();img=f'<img src="{data}" alt="{html.escape(case["id"])}">'
   else:img='<div class="pending">No completed image</div>'
   remote=folder/'remote-history.json';history=load(remote) if remote.exists() else None
   if history:
    t={x[0]:x[1].get('timestamp') for x in history['status']['messages']};seconds=round((t['execution_success']-t['execution_start'])/1000,3)
   else:seconds=entry.get('actual_server_execution_seconds') if entry else None
   row.append(f'<div><h3>{provider.upper()} / {seconds if seconds is not None else "pending"} s</h3>{img}</div>');pair[provider]=dict(image=str(image.relative_to(OUT)) if image else None,actual_server_seconds=seconds,report=entry)
  metrics.append(pair);cards.append('<section><h2>'+html.escape(case['id'])+'</h2><p>'+html.escape(case['prompt'])+'</p><div class="pair">'+''.join(row)+'</div><p>Criteria: '+html.escape('; '.join(case['criteria']))+'</p></section>')
 sheet.save(OUT/'comparison-contact-sheet.png');(OUT/'comparison-data.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding='utf-8')
 extras=[]
 for name,title in [('vault-native-alpha/on-three-backgrounds.png','Native alpha over white / purple / teal; original alpha unchanged'),('vault-reference-edit/image.png','Reference edit: original vault geometry, amber accents and added key')]:
  path=OUT/'qwen'/name
  if path.exists():extras.append('<section><h2>'+title+'</h2><img src="data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode()+'"></section>')
 content='<!doctype html><meta charset="utf-8"><title>Local image provider research comparison</title><style>body{font:16px Arial;color:#14212b;background:#e9edf2;margin:24px}section{page-break-after:always;background:white;padding:24px;margin:16px 0}.pair{display:flex;gap:24px}.pair>div{width:48%}img{width:100%;height:auto}.pending{height:400px;border:1px dashed #888}p{line-height:1.4}@media print{body{margin:0}section{margin:0}}</style><h1>Actual local image provider research comparison</h1><p>One seed per semantic task. Native model parameters differ and remain in comparison-data.json. Missing results are explicit. This is exploratory evidence, not commercial clearance or a statistical model ranking.</p>'+''.join(cards)+''.join(extras)
 (OUT/'comparison.html').write_text(content,encoding='utf-8');print('Wrote actual image comparison/contact/data (missing cases remain explicit)')
if __name__=='__main__':main()
