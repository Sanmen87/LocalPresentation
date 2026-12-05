"""Real local-provider acceptance through the app's shared GPU lease; owned QA only."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import time
from uuid import uuid4
import httpx
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--url',default='http://127.0.0.1:8080');ap.add_argument('--run',action='store_true');args=ap.parse_args()
    if not args.run:raise SystemExit('Pass --run for the authorized local-model check')
    out=ROOT/'test-results';name='Photo frames real QA · '+uuid4().hex[:8];pid=None;rid=None
    with httpx.Client(base_url=args.url+'/api',timeout=360,trust_env=False) as c:
        def api(method,path,**kw):
            r=c.request(method,path,**kw);r.raise_for_status();return r.json()
        def instances():
            r=httpx.get('http://127.0.0.1:1234/api/v1/models',timeout=10,trust_env=False);r.raise_for_status()
            return {m['key']:m.get('loaded_instances',[]) for m in r.json()['models']}
        before=instances()
        try:
            health=api('GET','/health');assert health['provider']=='lmstudio' and not health['mock'],health
            p=api('POST','/projects',json={'name':name,'topic':'Смысловое оформление фотографий','slide_count':4,'context_tokens':8192})
            pid=p['id'];(out/'photo-frames-llm-state.json').write_text(json.dumps({'project_id':pid,'name':name}),encoding='utf-8')
            samples=[('Экран создания презентации',['На экране сервиса видны поле темы, список проектов и кнопка создания.'],'Нужна иллюстрация интерфейса сервиса: помогает узнать экран. Текст — объяснение интерфейса.'),
                     ('Знакомство со спикером',['Спикер помогает участникам сделать первый проект.'],'Нужен портрет ведущего для знакомства с человеком. Лицо является важной информацией.'),
                     ('Команда проекта, 2026',['Команда вместе завершила первый проект.'],'Нужна совместная неформальная фотография команды как иллюстрация результата. Подпись при необходимости: Команда проекта, 2026'),
                     ('Один шаг за раз',['Уверенность приходит с практикой.'],'Один точный тезис. Изображение не требуется.')]
            outline={'slides':[{'title':t,'purpose':'Объяснение','bullets':b,'notes':n,'image_prompt':''} for t,b,n in samples]}
            p=api('PUT',f'/projects/{pid}/storyboard',json={'revision':p['revision'],'outline':outline})
            p=api('POST',f'/projects/{pid}/storyboard/approve',json={'revision':p['revision'],'outline':outline})
            run=api('POST',f'/projects/{pid}/design',json={'revision':p['revision'],'design':{'style':'editorial','semantic_design':True,'include_images':True,'design_prompt':'На первых трёх слайдах изображения помогают раскрыть содержание: интерфейс, портрет, командное фото. Подбери уместное оформление по смыслу. На четвёртом нужен только тезис, без изображения. Не меняй утверждённые формулировки.'}});rid=run['id']
            deadline=time.monotonic()+1200;last=None
            while time.monotonic()<deadline:
                run=next(r for r in api('GET',f'/projects/{pid}/runs') if r['id']==rid)
                marker=(run['status'],run['stage'],run['progress'])
                if marker!=last:print(json.dumps({'status':marker[0],'stage':marker[1],'progress':marker[2]}),flush=True);last=marker
                if run['status'] not in ('queued','running'):break
                time.sleep(2)
            assert run['status']=='completed',run
            p=api('GET',f'/projects/{pid}');report=api('GET',f'/runs/{rid}/visual');assert p['storyboard']['outline']==outline
            (out/'photo-frames-llm-scenes.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
            for slide,item in zip(p['presentation']['slides'],outline['slides']):
                text=[e['text'] for e in slide['elements'] if e['kind']=='text'];assert item['title'] in text and all(b in text for b in item['bullets'])
            framed=[e for s in p['presentation']['slides'] for e in s['elements'] if e['kind']=='image']
            assert framed,'Model selected no informative illustration'
            image=framed[0];slide=next(s for s in p['presentation']['slides'] if image in s['elements'])
            asset=api('POST',f'/projects/{pid}/assets/images?revision={p["revision"]}&name=Existing%20QA%20raster',content=(out/'image-generated-comfyui.jpg').read_bytes(),headers={'Content-Type':'image/jpeg'})
            image['asset_id']=asset['id'];p=api('PUT',f'/projects/{pid}/presentation',json={'revision':p['revision'],'presentation':p['presentation']})
            original=p['presentation'];slide=next(s for s in original['slides'] if s['id']==slide['id']);image=next(e for e in slide['elements'] if e['id']==image['id'])
            proposal=api('POST',f'/projects/{pid}/regenerate',json={'revision':p['revision'],'presentation':original,'slide_id':slide['id'],'element_id':image['id'],'instruction':'Измени только оформление выбранной фотографии: паспарту, тёмно-синяя обводка #223344 и белая подложка. Сохрани картинку, промпт, размер и положение. Текст не меняй.'})
            assert not proposal['mock'] and proposal['provider']=='lmstudio'
            changed=next(e for e in proposal['slide']['elements'] if e['id']==image['id'])
            (out/'photo-frames-llm-proposal.json').write_text(json.dumps({'original':image,'proposal':proposal},ensure_ascii=False,indent=2),encoding='utf-8')
            assert changed['effects']['frame']=='matte',changed['effects']
            assert changed['effects']['border_color'].lower()=='#223344' and changed['effects']['frame_color'].lower()=='#ffffff',changed['effects']
            assert changed['asset_id']==image['asset_id'] and changed['image_prompt']==image['image_prompt']
            assert all(changed[k]==image[k] for k in ('x','y','width','height','focal_x','focal_y','object_fit','z_index'))
            assert api('GET',f'/projects/{pid}')['presentation']==original,'Preview mutated the deck'
            candidate={**original,'slides':[proposal['slide'] if s['id']==slide['id'] else s for s in original['slides']]}
            p=api('PUT',f'/projects/{pid}/presentation',json={'revision':p['revision'],'presentation':candidate})
            assert next(e for s in p['presentation']['slides'] for e in s['elements'] if e['id']==image['id'])['effects']['frame']=='matte'
            p=api('PUT',f'/projects/{pid}/presentation',json={'revision':p['revision'],'presentation':original})
            assert p['presentation']==original
            pdf=c.get(f'/projects/{pid}/export/pdf',timeout=120);pdf.raise_for_status();assert len(PdfReader(BytesIO(pdf.content)).pages)==4
            (out/'photo-frames-llm.pdf').write_bytes(pdf.content)
            after=instances();assert before==after,'Loaded model ownership/context changed'
            report.update(provider='lmstudio',mock=False,scoped_frame=changed['effects'],pixels_prompt_geometry_preserved=True,preview_apply_undo=True,approved_text_unchanged=True,loaded_instances_before=before,loaded_instances_after=after)
            (out/'photo-frames-llm.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
            print(json.dumps({'scenes':[(s['kind'],s['image_frame'],s['image_caption']) for s in report['scenes']],'scoped_frame':changed['effects']['frame'],'preserved_model_instances':True},ensure_ascii=False),flush=True)
        finally:
            if pid:
                if rid:
                    run=next(r for r in api('GET',f'/projects/{pid}/runs') if r['id']==rid)
                    if run['status'] in ('queued','running'):api('POST',f'/runs/{rid}/cancel')
                p=api('GET',f'/projects/{pid}');assert p['brief']['name']==name
                p=api('DELETE',f'/projects/{pid}?revision={p["revision"]}');api('DELETE',f'/projects/{pid}/permanent?revision={p["revision"]}')


if __name__=='__main__':main()
