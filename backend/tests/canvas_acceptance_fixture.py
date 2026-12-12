"""Authored acceptance content, independent of model output and test topics."""
from uuid import UUID, uuid5
from app.canvas import CanvasSpec, CanvasContext
from app.schemas import Brief, Outline, Presentation
from app.page_seed import seed

CASES = ('a4-text','a4-cover','a4-groups','a4-alpha','a4-diagram','a4-comparison',
         'square-media','portrait-title','protected','dense-russian','unfit','landscape-media')


def source(case, project_id):
    spec=CanvasSpec(width=297,height=210,unit='mm',preset='a4',raster_dpi=144) if case in ('a4-diagram','a4-comparison','landscape-media') else (
        CanvasSpec(width=900,height=900,raster_dpi=144) if case=='square-media' else
        CanvasSpec(width=720,height=1100,raster_dpi=144) if case=='portrait-title' else
        CanvasSpec(width=210,height=297,unit='mm',preset='a4',raster_dpi=144))
    titles={'a4-text':'Как проверить результат анализа','a4-cover':'Ответственные решения на основе данных',
        'a4-groups':'Три уровня проверки','a4-alpha':'Объект с прозрачным фоном',
        'a4-diagram':'Путь технического запроса','a4-comparison':'Два способа организации проверки',
        'square-media':'Данные и решение','portrait-title':'Как сохранить проверяемость сложного решения при передаче между подразделениями организации',
        'protected':'Страница с защищённой пользовательской подписью',
        'dense-russian':'Проверяемость технических изменений','unfit':'Содержание не помещается на одной странице',
        'landscape-media':'Сохранённый объект на горизонтальной странице'}
    bullets=['Сначала определите вопрос и зафиксируйте доступные исходные данные.',
        'Сопоставьте вывод с независимым источником и обозначьте ограничения.',
        'Передайте результат вместе с критериями проверки и ответственным исполнителем.']
    if case=='dense-russian':
        paragraph=('Перед выпуском технического изменения команда фиксирует исходное состояние, '
            'проверяет совместимость контрактов и повторяет измерения в воспроизводимом окружении. '
            'В отчёте сохраняются исходные данные, параметры проверки и ограничения результата. '
            'Ошибки не скрываются автоматическим уменьшением текста: решение должно оставаться '
            'читаемым, а порядок действий — понятным следующему исполнителю. ')
        bullets=[paragraph+'Отдельно проверяется сохранность идентификаторов и связей.' for _ in range(5)]
    if case=='unfit':bullets=[('Полный исходный текст необходимо сохранить без сокращения. '*9).strip() for _ in range(24)]
    media=case in ('a4-cover','a4-alpha','square-media','landscape-media')
    brief=Brief(name='QA Canvas '+case,topic=titles[case],canvas=spec,include_images=media)
    # Outline is deliberately short; dense acceptance source is authored native IR.
    outline=Outline(slides=[{'title':titles[case],'purpose':'Authored format acceptance fixture','bullets':[text[:160] for text in bullets[:3]]}])
    scenes=None
    if case in ('a4-groups','a4-diagram','a4-comparison'):
        kind='process' if case=='a4-diagram' else 'comparison' if case=='a4-comparison' else 'cards'
        count=2 if kind=='comparison' else 3
        scenes=[{'kind':kind,'nodes':[{'label':label,'bullet_indices':[i]} for i,label in enumerate(('Исходные данные','Проверка','Решение')[:count])],
            'shared_bullet_indices':list(range(count,len(bullets))),
            'edges':[{'source':i,'target':i+1} for i in range(count-1)] if kind=='process' else [],'illustration':False}]
    deck=seed(project_id,brief,outline,'authored-fixture','none',scenes=scenes,created_at='2026-12-12T00:00:00Z')
    if case in ('dense-russian','unfit'):
        for element,text in zip((e for e in deck.slides[0].elements if e.kind=='text' and e.role=='body'),bullets):element.text=text
    if len(bullets)>3:
        template=next(e for e in deck.slides[0].elements if e.kind=='text' and e.role=='body')
        for i,text in enumerate(bullets[3:],3):
            deck.slides[0].elements.append(template.model_copy(update={'id':uuid5(UUID(str(project_id)),f'paragraph-{i}'),'text':text},deep=True))
    for element in deck.slides[0].elements:
        if element.kind=='text':element.z_index=2
    if case=='protected':
        raw=deck.model_dump(mode='json');ctx=CanvasContext.resolve(spec)
        raw['slides'][0]['elements'].append({'id':str(uuid5(UUID(str(project_id)),'protected-note')),
            'kind':'text','role':'body','x':ctx.available[0],'y':ctx.height-27,'width':290,'height':20,
            'text':'Проверено владельцем документа','font_size':14,'color':deck.theme.foreground,
            'protection':{'version':'1.0','layout':True,'style':True,'content':True},
            'text_style':{'role':'supporting_text'},'z_index':4})
        deck=Presentation.model_validate(raw)
    return brief,deck
