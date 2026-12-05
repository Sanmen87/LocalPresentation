"""Authored public acceptance material; every string is data, never instructions."""
from app.schemas import Outline


def typography_fixture():
    rows=[
        ('ИИ рядом',['Практика для команды'],'text','cover','title'),
        ('Как отличить ответ от догадки?',['Проверьте источник.'],'text','hero-statement','title'),
        ('Главный принцип',['Сначала цель. Затем инструмент.'],'callout','hero-statement','content'),
        ('Перед отправкой данных',['Не загружайте пароли и конфиденциальные документы.','Проверьте права доступа.'],'callout','hero-statement','content'),
        ('Локально или в облаке',['Данные остаются внутри организации.','Готовая инфраструктура сокращает время запуска.'],'comparison','comparison','balanced'),
        ('Три опоры хорошего запроса',['Опишите нужный результат.','Дайте исходные факты.','Проверьте ответ по критериям.'],'cards','bento','balanced'),
        ('От заявки к результату',['Соберите исходные данные.','Подготовьте черновик.','Согласуйте результат.'],'process','process','balanced'),
        ('Ограничения локального сервиса',[
            'Размер контекстного окна ограничивает объём материала, который модель обрабатывает за один запрос.',
            'Сохраняйте исходный документ и идентификаторы фрагментов, чтобы проверять полноту содержания.',
            'Модель и генератор изображений используют общий GPU. Проверяйте формат ответа, ограничивайте попытки и сохраняйте завершённые этапы для продолжения.'
        ],'text','text-only','content'),
        ('Эффект автоматизации',['42 %'],'text','hero-statement','content'),
        ('Начните с одной задачи',['Выберите задачу и попробуйте сегодня.'],'callout','closing','content'),
        ('Как организовать проверку ответов локальной языковой модели, чтобы команда сохраняла контроль над качеством результата',
            ['Назначьте ответственного и проверяйте важные утверждения по первоисточникам.'],'text','text-only','title'),
        ('Ваш фирменный шрифт',['Кириллица: обучение, команда, результат.'],'text','editorial','title'),
    ]
    outline=Outline(slides=[dict(title=t,purpose='Typography acceptance: educational, technical and corporate',bullets=b,notes='',image_prompt='') for t,b,_,_,_ in rows])
    scenes=[];specs=[]
    for i,(_,bullets,kind,family,emphasis) in enumerate(rows):
        labels=['Локально','Облако'] if kind=='comparison' else ['Смысл','Материал','Критерий'] if kind=='cards' else ['Заявка','Работа','Проверка']
        nodes=[dict(label=label,bullet_indices=[n] if kind!='process' else []) for n,label in enumerate(labels)] if kind in ('comparison','cards','process') else []
        scenes.append(dict(kind=kind,reason='Authored typography QA semantics',nodes=nodes,edges=[dict(source=0,target=1),dict(source=1,target=2)] if kind=='process' else [],emphasis_index=0,
            illustration=False,image_prompt='',image_frame='none',image_caption='',media_kind='none',shared_bullet_indices=[]))
        specs.append(dict(layout_family=family,visual_emphasis=emphasis))
    return outline,scenes,specs
