"""Isolated paired acceptance corpus, fixed text, no project access."""
import asyncio
import json
import time
from pathlib import Path
from uuid import NAMESPACE_URL,uuid5

from app.adaptive_director import direct,authored
from app.core import Settings,write_json
from app.professional_collection import collection
from app.providers import metrics
from app.resources import ResourceManager
from app.schemas import Brief, Outline
from art_vision import capture
from art_images import check_idle

OUT = Path('test-results/adaptive-v2')
# Synthetic data, including the percentage. The model has no authority to alter it.
CASES = {
    'technical': [
        ('Вычисления на краю сети','Как передать анализ данных полевой команде'),
        ('Два подхода','В облаке вычисления зависят от связи.','Локальный узел работает без интернета.'),
        ('Три этапа обработки','Собрать показания','Проверить сигнал','Сохранить вывод'),
        ('Связь с лабораторией','После экспедиции команда синхронизирует журнал измерений.'),
        ('Сначала проверьте автономность','Отключите сеть и повторите весь маршрут обработки.')],
    'business': [
        ('Сервис без очереди','Пилотный проект для региональной сети'),
        ('Два варианта','Общий поток направляет все заявки в одну очередь.','Приоритетная линия отделяет повторные обращения.'),
        ('Этапы запуска','Выбрать филиал','Обучить команду','Сравнить время ответа'),
        ('68%','Доля заявок, решённых при первом обращении в учебном примере.'),
        ('Решение на следующий квартал','Провести пилот в одном филиале и оценить нагрузку.')],
    'education': [
        ('Мастерская наблюдений','Как научиться видеть детали и проверять догадки'),
        ('Факт или версия','Факт можно зафиксировать.','Версию нужно проверить.'),
        ('Три шага наблюдателя','Задать вопрос','Записать детали','Сопоставить записи'),
        ('Полевой дневник','Пометьте дату и место.','Зарисуйте объект.','Сформулируйте вывод.'),
        ('Посмотрите ещё раз','Какое наблюдение заставило вас изменить мнение?')]
}
PAIR = {'technical':0,'business':2,'education':4}


def fixture(name,index):
    package=collection()[index]
    data=CASES[name]
    brief=Brief(name=data[0][0],topic=data[0][1],slide_count=len(data),style='template',
        template_id=uuid5(NAMESPACE_URL,package.spec.professional.key),include_images=name=='technical',
        slide_image_policies={4:'required'} if name=='technical' else {})
    outline=Outline(slides=[dict(title=t,purpose=t,bullets=b,
        image_prompt='Two field scientists with a portable computer in the mountains.' if name=='technical' and i==3 else '')
        for i,(t,*b) in enumerate(data)])
    return package,brief,outline


async def plans():
    check_idle()
    OUT.mkdir(exist_ok=True,parents=True)
    raw=[]
    provider=capture.CapturingProvider(Settings(data_dir=OUT/'owned',provider='lmstudio',lmstudio_model='google/gemma-4-12b',
        lmstudio_url='http://127.0.0.1:1234',lmstudio_max_tokens=600,max_attempts=2,api_token=''),raw)
    manager=ResourceManager()
    manager.preflight(8*1024**3)
    async with manager.lease(provider,'adaptive-study'):
        for name,index in PAIR.items():
            package,brief,outline=fixture(name,index)
            state={}
            path=OUT/(name+'-plan.json')
            raw.clear()
            usage=[]
            token=metrics.sink.set(usage.append)
            start=time.perf_counter()
            try:
                result=await direct(package.spec,brief,outline,provider,state,lambda:write_json(path,state))
                print(name,[d.model_dump() for d in result],flush=True)
            finally:
                metrics.sink.reset(token)
                state.update(seconds=time.perf_counter()-start,raw=raw,usage=usage,model=provider.settings.lmstudio_model)
                write_json(path,state)
    write_json(OUT/'planning-lease.json',manager.observations)


if __name__=='__main__':
    asyncio.run(plans())
