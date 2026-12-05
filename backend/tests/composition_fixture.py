"""Authored public QA content shared by tests and the reproducible pilot."""
from app.schemas import Outline

def fixture():
    items=[
        ('ИИ без магии', ['Практическое занятие: от первого запроса до осознанного выбора инструмента.'], 'text'),
        ('Подписка или API', ['Подписка даёт готовый интерфейс и понятный ежемесячный платёж.', 'API позволяет встроить модель в собственный процесс и платить за использование.'], 'comparison'),
        ('Три полезных навыка', ['Сформулируйте цель и укажите аудиторию результата.', 'Добавьте факты, ограничения и пример ожидаемого ответа.', 'Проверьте результат и уточните запрос по необходимости.'], 'cards'),
        ('Как работает доступ', ['Устройство подключается к интернету.', 'Аккаунт открывает доступ к выбранному сервису.', 'Перед началом работы проверьте настройки конфиденциальности.'], 'process'),
        ('Сначала безопасность', ['Не отправляйте пароли и конфиденциальные документы в непроверенный сервис.', 'Проверяйте факты по первоисточникам и сохраняйте собственную копию результата.'], 'callout'),
        ('Экономика использования ИИ', ['Бесплатные версии подходят для знакомства с инструментами и обучения основам промптинга.', 'Ограничения бесплатных версий — нормальный этап обучения.', 'Сначала изучите возможности одного сервиса, затем выбирайте подписку под конкретные задачи.'], 'text'),
        ('Теперь ваша очередь', ['Выберите одну повседневную задачу и составьте запрос с понятным критерием успеха.'], 'text'),
    ]
    outline=Outline(slides=[dict(title=t,purpose='Объяснить практический смысл',bullets=b,notes='',image_prompt='') for t,b,k in items])
    scenes=[]
    for i,(title,bullets,kind) in enumerate(items):
        labels=['Подписка','API'] if kind=='comparison' else ['Цель','Контекст','Проверка'] if kind=='cards' else ['Устройство','Интернет','Сервис']
        nodes=[dict(label=label,bullet_indices=[n] if kind!='process' else []) for n,label in enumerate(labels)] if kind in ('comparison','cards','process') else []
        media=i in (1,2,3,5)
        scenes.append(dict(version='1.0',kind=kind,reason='Frozen QA fixture; authored semantics',nodes=nodes,
            edges=[dict(source=0,target=1),dict(source=1,target=2)] if kind=='process' else [],
            emphasis_index=0,illustration=media,image_prompt='An editorial workspace with a laptop' if media else '',
            image_frame='soft' if media else 'none',image_caption='',media_kind='photo' if media else 'none',shared_bullet_indices=[]))
    # Scene contracts have no generic version field.
    for scene in scenes:scene.pop('version')
    return outline,scenes
