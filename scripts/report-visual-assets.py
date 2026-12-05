"""Assemble complete Phase 4.4/4.5 paired evidence, without provider calls."""
import argparse,hashlib,json
from pathlib import Path
from PIL import Image,ImageDraw
from pypdf import PdfReader,PdfWriter

def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,default=Path('test-results/visual-assets-v1'));args=ap.parse_args();root=args.root
    manifest=read(root/'phase44-manifest.json');assert all(hashlib.sha256((root/'phase44'/p).read_bytes()).hexdigest()==sha for p,sha in manifest.items())
    before=PdfWriter();after=PdfWriter();names=['educational','technical','corporate'];summary={};collected={n:{} for n in ('asset-plan','asset-manifest','image-generation-report','effective-prompts','composition-decisions','presentation-ir','quality-report','performance-report')}
    comparison=Image.new('RGB',(1280,48+21*380),'#d9dce4');d=ImageDraw.Draw(comparison);d.text((12,12),'Completed Phase 4.4 Director / Phase 4.5 real visual assets',fill='#111')
    for ci,key in enumerate(names):
        folder=root/key;base=root/'phase44'/key;source=read(folder/'approved-storyboard.json');deck=read(folder/'presentation-ir.json');old=read(base/'presentation-ir.json')
        assert len(deck['slides'])==len(old['slides'])==len(source['slides'])==7
        fonts=lambda p:{v['sha256'] for v in read(p/'physical-fonts.json').values()}
        assert fonts(folder)==fonts(base)
        assert {k:v for k,v in deck['theme'].items() if k!='font_asset_id'}=={k:v for k,v in old['theme'].items() if k!='font_asset_id'}
        reports=read(folder/'composition-decisions.json')
        assert all(r['candidate_count']<=6 and r['measurement_rounds']<=2 and r['score']==max(c['score'] for c in r['candidates'] if c['valid']) for r in reports)
        pdf=PdfReader(folder/'visual-assets.pdf');assert len(pdf.pages)==7
        for i,(slide,s) in enumerate(zip(deck['slides'],source['slides'])):
            text='\n'.join(e['text'] for e in slide['elements'] if e['kind']=='text');assert s['title'] in text and all(b in text for b in s['bullets'])
            printed=''.join(pdf.pages[i].extract_text().split());assert ''.join(s['title'].split()) in printed and all(''.join(b.split()) in printed for b in s['bullets'])
        sheet=Image.new('RGB',(1280,48+7*380),'#d9dce4');draw=ImageDraw.Draw(sheet);draw.text((12,12),key+' / completed before / real after',fill='#111')
        for i in range(7):
            for col,path in enumerate((base/f'slide-{i+1:02d}.png',folder/'individual-slide-renders'/f'slide-{i+1:02d}.png')):
                with Image.open(path) as im:thumb=im.convert('RGB').resize((640,360))
                sheet.paste(thumb,(col*640,48+i*380));comparison.paste(thumb,(col*640,48+(ci*7+i)*380))
        sheet.save(folder/'comparison-contact-sheet.png');(folder/'baseline.pdf').write_bytes((base/'presentation.pdf').read_bytes())
        for page in PdfReader(base/'presentation.pdf').pages:before.add_page(page)
        for page in pdf.pages:after.add_page(page)
        for n in collected:collected[n][key]=read(folder/(n+'.json'))
        summary[key]=dict(slides=7,text_verbatim=True,same_palette_and_physical_fonts=True,images=len(read(folder/'asset-manifest.json')),before_status='completed',after_status='completed',
            caveat='Sequential stochastic scene choices; source text/fonts/palette identical. Candidate explicitly requires cover media; baseline used auto. Not a controlled speed ablation.')
    with (root/'baseline.pdf').open('wb') as f:before.write(f)
    with (root/'visual-assets.pdf').open('wb') as f:after.write(f)
    comparison.save(root/'comparison-contact-sheet.png')
    for n,v in collected.items():write(root/(n+'.json'),v)
    write(root/'comparison-verification.json',summary)
    print('Three completed identical-storyboard comparisons assembled; human visual inspection required separately.')
if __name__=='__main__':main()
