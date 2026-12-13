"""Typeset reviewer notes and place original PDF pages without rasterizing slide text."""
from io import BytesIO
from html import escape
from pathlib import Path
from pypdf import PdfReader,PdfWriter,Transformation

from app.renderers.engine import rendered_page
from adaptive_study import OUT


NOTES={
    'technical':('Технологии','Полевые записи',[
        ('Слои вместо пустой колонки','Мотив структуры помогает открыть техническую тему. В A подзаголовок выглядит самостоятельным тезисом. В B и C он привязан к заголовку.'),
        ('Нужен ли разделитель','У A вертикальная линия явно делит два подхода. B добавляет асимметричный цветовой акцент. У C разница между вариантами слабее, чем в A.'),
        ('От списка к маршруту','Номера и стрелки задают порядок. Заголовок занимает свободную левую часть. Маленькие наконечники можно принять за галочки, это заметила и Vision.'),
        ('Один файл, две позиции','В B иллюстрация открывает страницу. В C глаз сначала встречает заголовок. Оба варианта крупнее A. Во всех трёх случаях сверены хеши исходного PNG.'),
        ('Связь с обложкой','Линии возвращают к теме сигнала, но на сетке они избыточны. Legacy быстрее доносит конкретную инструкцию при коротком показе.')]),
    'business':('Бизнес','Северный курс',[
        ('Фигура как знак','Складка компактнее старой маршрутной линии. На титуле она напоминает знак компании, хотя настоящего логотипа в проекте нет.'),
        ('Сравнение двух очередей','Карточки C собирают два режима работы. В A нейтральная граница точнее передаёт равноправие вариантов, чем разноцветные линии B.'),
        ('Порядок действий','В C цифры помогают прочитать маршрут. По сравнению с первой итерацией уменьшены наконечники и расширены зазоры. Они всё ещё близко к строкам.'),
        ('Доля или число','B показывает часть целого через кольцо. C отдаёт всё внимание числу. Оба используют ровно 68% из учебного примера. В A метрика выглядит мелкой подписью.'),
        ('Пауза перед решением','C отказался от орнамента и крупно поставил решение в центре. В B переплетение линий конкурирует с призывом к действию.')]),
    'education':('Обучение','Печатный цех',[
        ('Движение на обложке','Веер задаёт узнаваемый силуэт и поддерживает тему наблюдения. В A светлая плашка и центрирование оставляют меньше индивидуальности.'),
        ('Два пересекающихся понятия','Круги дают визуальную метафору. Плашки B яснее отделяют определения. В C больше воздуха, но тонкая штриховка требует проверки на проекторе.'),
        ('Три шага','Полосы и направление связей превращают три пункта в процесс. Средняя светлая полоса заметно слабее боковых. Это ограничение палитры.'),
        ('Повтор без нового смысла','В C три веера напоминают обложку, но никак не объясняют различия между действиями. Здесь предпочтительнее B или старые спокойные карточки A.'),
        ('Слишком громкое завершение','Крупный заголовок работает. Полосы напоминают эквалайзер, хотя речь о наблюдениях. Vision ошибочно увидела пересечение со строкой. На PNG между ними есть зазор.')])
}


def build():
    # Fixed local audit stationery. No model or package strings enter markup.
    html="""<!doctype html><meta charset="utf-8"><style>
    @page {size:2040pt 1280pt;margin:0}
    * {box-sizing:border-box} body{margin:0;font:24pt Arial;color:#142633}
    section{width:2040pt;height:1280pt;background:#e8edeb;position:relative;break-after:page}
    section:last-child{break-after:auto}
    header,aside{position:absolute;left:40pt;top:24pt;font:bold 20pt Arial;letter-spacing:1pt}
    aside{top:644pt} small{position:absolute;left:1040pt;top:24pt;font:bold 20pt Arial;letter-spacing:1pt}
    article{position:absolute;left:1040pt;top:700pt;width:960pt;height:540pt;padding:56pt;background:#102634;color:white}
    b{font:bold 20pt Arial;color:#86dcc6} h1{font:bold 40pt/1.1 Georgia;margin:30pt 0 24pt}
    p{font:27pt/1.35 Arial;margin:0} footer{position:absolute;bottom:36pt;color:#c5d6df;font:17pt Arial}
    </style>"""
    inputs=[]
    for group,(category,style,notes) in NOTES.items():
        readers=[PdfReader(OUT/(group+'-'+key)/'deck.pdf') for key in 'ABC']
        for i,(title,body) in enumerate(notes):
            inputs.append([r.pages[i] for r in readers])
            html+=f"""<section><header>A　 /　 LEGACY</header><small>B　 /　 АВТОРСКИЙ ПЛАН</small>
            <aside>C　 /　 GEMMA 4</aside><article><b>{escape(category)}　 /　 {escape(style)}　 ·　 {i+1} из 5</b>
            <h1>{escape(title)}</h1><p>{escape(body)}</p><footer>Вариант D использует те же страницы C с отдельной оценкой Vision.</footer></article></section>"""
    with rendered_page(html) as browser:
        assert browser.locator('article').evaluate_all('(xs)=>xs.every(x=>x.querySelector("p").getBoundingClientRect().bottom < x.querySelector("footer").getBoundingClientRect().top)')
        background=PdfReader(BytesIO(browser.pdf(prefer_css_page_size=True,print_background=True)))
    writer=PdfWriter()
    for page,slides in zip(background.pages,inputs,strict=True):
        target=writer.add_page(page)
        for slide,(x,y) in zip(slides,[(40,580+80),(1040,660),(40,40)]):
            target.merge_transformed_page(slide,Transformation().translate(x,y))
    writer.write(OUT/'review.pdf')
    assert len(PdfReader(OUT/'review.pdf').pages)==15


if __name__=='__main__':
    build()
