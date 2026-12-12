"""Authored dense telemetry + native user-object/archived-Qwen review cases.

Real Chromium measurement/export, no model/scheduler/production database.
"""
import argparse,copy,json,sys
from pathlib import Path
from uuid import uuid5,NAMESPACE_URL
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'backend'),str(ROOT/'scripts')]
from app.schemas import Element,Slide,ArtisticCompositionSpec,BlockEffects,ObjectProtection
from app.typography_contracts import TextStyle
from app.experimental_engine import redesign
from app.core import write_json
import importlib.util
spec=importlib.util.spec_from_file_location('paired',ROOT/'scripts/check-kimi-design.py');paired=importlib.util.module_from_spec(spec);spec.loader.exec_module(paired)

def uid(name):return uuid5(NAMESPACE_URL,'localpresentation:phase4.6.2:'+name)
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--phase463',action='store_true');parser.add_argument('--phase47',action='store_true');parser.add_argument('--output',type=Path);parser.add_argument('--fixture-root',type=Path);args=parser.parse_args()
    if args.fixture_root:
        ROOT=args.fixture_root.resolve();paired.ROOT=ROOT
    out=args.output or ROOT/('test-results/shared-composition-core-v1/additional' if args.phase47 else 'test-results/integration-stabilization/additional' if args.phase463 else 'test-results/kimi-independent-review/additional');out.mkdir(parents=True,exist_ok=True)
    if args.output:assert not (out/'inputs').exists(),'Preserve earlier acceptance outputs'
    base,_,fonts,_,_=paired.load_case('technical',ROOT/'test-results',out/'inputs')
    title=next(e for s in base.slides for e in s.elements if e.kind=='text' and e.role=='title')
    body=next(e for s in base.slides for e in s.elements if e.kind=='text' and e.role=='body' and e.weight==400)
    elements=[Element(id=uid('title'),kind='text',role='title',text='Локальная телеметрия: доставка и восстановление',x=64,y=52,width=1152,height=130,font_size=40,color=base.theme.foreground,font_asset_id=title.font_asset_id,weight=700,text_style=TextStyle(role='slide_title'))]
    texts=[
        ('Приём события','Датчик записывает измерение вместе с идентификатором события и временем наблюдения. Приёмник проверяет обязательные поля, единицы измерения и формат значения. Некорректный пакет сохраняется для диагностики отдельно от очереди принятых событий.'),
        ('Повторная доставка','Локальная очередь хранит событие до подтверждения приёма. После обрыва соединения отправитель повторяет передачу с тем же идентификатором. Получатель проверяет журнал обработки и возвращает сохранённый результат вместо повторного выполнения действия.'),
        ('Восстановление','Диагностика сопоставляет исходный пакет, запись очереди и результат обработки по идентификатору. При восстановлении воспроизводится только незавершённый этап. История попыток остаётся доступной, а завершённое измерение не подменяется новым значением.')]
    for i,(label,text) in enumerate(texts):
        x=64+i*392;gid='telemetry-'+str(i)
        elements.append(Element(id=uid(gid+'-panel'),kind='shape',group_id=gid,shape_purpose='semantic_container',container_style='plain',x=x,y=220,width=368,height=420,z_index=0))
        elements.append(Element(id=uid(gid+'-label'),kind='text',role='body',group_id=gid,text=label,x=x+8,y=236,width=352,height=50,font_size=26,color=base.theme.accent,font_asset_id=title.font_asset_id,weight=700,text_style=TextStyle(role='card_title')))
        elements.append(Element(id=uid(gid+'-body'),kind='text',role='body',group_id=gid,text=text,x=x+8,y=294,width=352,height=340,font_size=22,color=base.theme.foreground,font_asset_id=body.font_asset_id,text_style=TextStyle(role='body')))
    dense=Slide(id=uid('dense'),title='Локальная телеметрия',layout='custom',semantic_kind='cards',elements=elements,composition=ArtisticCompositionSpec(layout_family='bento',visual_emphasis='balanced'),notes='',source_ids=[])
    base.slides=[dense]
    media,_,media_fonts,images,_=paired.load_case('media',ROOT/'test-results',out/'inputs')
    media.slides=[media.slides[2].model_copy(deep=True)]
    sticker=Element(id=uid('user-sticker'),kind='shape',x=80,y=650,width=120,height=38,shape_purpose='decoration',fill='#FF8844',radius=14,effects=BlockEffects(shadow='soft'))
    if args.phase463 or args.phase47:
        sticker.shape_purpose='semantic_container';sticker.group_id='user-panel'
        sticker.effects=BlockEffects(frame='line',border_width=2,border_color='#C95700')
        sticker.protection=ObjectProtection(provenance='user',layout=True,style=True,content=True)
    media.slides[0].elements.append(sticker)
    for name,before,loader,face in [('dense-telemetry',base,None,fonts),('user-objects-qwen',media,images,media_fonts)]:
        folder=out/name;folder.mkdir(exist_ok=True)
        after,report=redesign(before,image_loader=loader,font_loader=face)
        for a,b in zip(before.slides,after.slides):
            assert {e.id:e.text for e in a.elements}=={e.id:e.text for e in b.elements}
            if name=='user-objects-qwen':
                assert next(e for e in b.elements if e.id==sticker.id).model_dump()==sticker.model_dump()
                old=next(e for e in a.elements if e.kind=='image');new=next(e for e in b.elements if e.id==old.id)
                for key in ('asset_id','image_generation','image_media','effects','image_prompt','object_fit','focal_x','focal_y'):assert getattr(old,key)==getattr(new,key)
        write_json(folder/'baseline-ir.json',before.model_dump(mode='json'));write_json(folder/'candidate-ir.json',after.model_dump(mode='json'));write_json(folder/'layout-decisions.json',report)
        rows_a,_=paired.render(before,folder/'baseline-individual-slide-renders','baseline',face,loader)
        rows_b,_=paired.render(after,folder/'individual-slide-renders','candidate',face,loader)
        paired.comparison_sheet(folder/'baseline-individual-slide-renders',folder/'individual-slide-renders',folder/'comparison-contact-sheet.png',name)
        facts=paired.facts(after,rows_b);assert not any(r['overflows'] for r in facts)
        write_json(folder/'verification.json',dict(native_identity_and_text=True,preserved_user_object=name=='user-objects-qwen',existing_qwen_pixels_reused=name=='user-objects-qwen',model_calls=0,gpu_calls=0,overflows=0,source='Authored review case, not fresh AI output',fallbacks=report['fallbacks']))
        print(name,report['slides'][0]['selected_strategy'],report['fallbacks'],flush=True)

if __name__=='__main__':main()
