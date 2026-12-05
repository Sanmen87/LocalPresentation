"""Browse topics, search, generate from a pattern style, save/move a user style.

Removes only this run's marked fixture project/style. Use a MOCK server for fast QA.
"""
import argparse
import json
import os
from io import BytesIO
from pathlib import Path
from uuid import uuid4
from playwright.sync_api import sync_playwright, expect
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH',str(ROOT/'.cache/ms-playwright'))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--url',default='http://127.0.0.1:5173');args=parser.parse_args()
    marker=uuid4().hex[:8];name='Catalog QA · '+marker;style_name='Catalog saved · '+marker
    output=ROOT/'test-results';output.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser=p.chromium.launch();context=browser.new_context(viewport={'width':1440,'height':1100},accept_downloads=True)
        page=context.new_page();errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto(args.url,wait_until='networkidle')
        page.get_by_role('button',name='Шаблоны',exact=True).click()
        expect(page.locator('.template-topic-card')).to_have_count(6)
        page.screenshot(path=str(output/'catalog-topics.png'),full_page=True,animations='disabled')
        page.get_by_role('button',name='Технологии и AI',exact=True).click()
        expect(page.locator('.template-library-card')).to_have_count(4)
        page.get_by_role('searchbox').fill('Бумажный')
        expect(page.get_by_role('heading',name='Бумажный минимализм',exact=True)).to_be_visible()
        page.get_by_role('button',name='Все темы',exact=True).click()
        page.get_by_role('button',name='Технологии и AI',exact=True).click()
        page.screenshot(path=str(output/'catalog-technology.png'),full_page=True,animations='disabled')
        grid=page.locator('.template-library-card').filter(has=page.get_by_role('heading',name='Инженерная сетка',exact=True))
        assert '40px' in grid.locator('.template-sample').evaluate('el=>getComputedStyle(el).backgroundSize')
        grid.get_by_label('Цвет градиента: Инженерная сетка',exact=True).fill('#557799')
        grid.get_by_role('button',name='Использовать',exact=True).click()
        dialog=page.get_by_role('dialog')
        dialog.get_by_label('Название проекта',exact=True).fill(name)
        dialog.get_by_label('О чём презентация?',exact=True).fill('Тестовый план изучения API и архитектуры локального приложения')
        dialog.get_by_label('Для кого?',exact=True).fill('Команда разработчиков')
        dialog.get_by_label('Количество слайдов',exact=True).fill('3')
        expect(dialog.get_by_role('checkbox')).not_to_be_checked();expect(dialog.get_by_role('checkbox')).to_be_disabled()
        dialog.get_by_role('button',name='Создать презентацию',exact=True).click()
        expect(page.get_by_role('heading',name=name,exact=True)).to_be_visible();pid=page.url.split('#')[-1]
        page.get_by_role('button',name='Создать слайды',exact=True).first.click()
        expect(page.get_by_role('button',name='Добавить блок',exact=True)).to_be_visible(timeout=300000)
        page.get_by_role('tab',name='Фон',exact=True).click()
        expect(page.get_by_role('combobox',name='Сетка и точки',exact=True)).to_have_value('grid')
        page.get_by_label('Шаг узора, px',exact=True).fill('66')
        page.get_by_role('button',name='Сохранить',exact=True).click()
        expect(page.get_by_text('Сохранено локально',exact=True)).to_be_visible()
        saved=context.request.get(args.url+f'/api/projects/{pid}').json()
        assert saved['presentation']['theme']['background_style']['pattern']['spacing']==66
        assert all(el['kind']=='text' for slide in saved['presentation']['slides'] for el in slide['elements'])
        page.get_by_role('button',name='Сохранить стиль в шаблоны',exact=True).click()
        page.get_by_label('Название шаблона',exact=True).fill(style_name)
        page.get_by_role('combobox',name='Раздел библиотеки',exact=True).select_option('education')
        page.get_by_role('dialog').get_by_role('button',name='Сохранить',exact=True).click()
        expect(page.get_by_text('Стиль сохранён в библиотеке',exact=True)).to_be_visible()
        page.get_by_role('button',name='Шаблоны',exact=True).click()
        page.get_by_role('button',name='Обучение и лекции',exact=True).click()
        own=page.locator('.template-library-card').filter(has=page.get_by_role('heading',name=style_name,exact=True))
        own.get_by_role('combobox',name=f'Раздел библиотеки: {style_name}',exact=True).select_option('business')
        expect(own).to_have_count(0)
        page.get_by_role('button',name='Все темы',exact=True).click()
        page.get_by_role('button',name='Бизнес и отчёты',exact=True).click()
        expect(page.get_by_role('heading',name=style_name,exact=True)).to_be_visible()
        style=next(row for row in context.request.get(args.url+'/api/templates').json() if row['name']==style_name)
        assert style['category']=='business' and style['revision']==2
        page.set_viewport_size({'width':390,'height':844})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=str(output/'catalog-mobile.png'),full_page=True,animations='disabled')
        page.get_by_role('dialog').get_by_role('button',name='Закрыть',exact=True).click()
        page.set_viewport_size({'width':1440,'height':1100})
        with page.expect_download() as downloaded:page.get_by_role('button',name='PDF',exact=True).click()
        pdf_path=output/'catalog-grid.pdf';downloaded.value.save_as(pdf_path)
        assert len(PdfReader(BytesIO(pdf_path.read_bytes())).pages)==3
        page.get_by_role('button',name='Шаблоны',exact=True).click()
        page.get_by_role('button',name='Свой дизайн с LLM',exact=True).click()
        expect(page.get_by_role('radio',name='Aa Дизайн по описанию',exact=True)).to_be_checked()
        expect(page.get_by_label('Описание дизайна',exact=True)).to_be_visible()
        page.get_by_role('dialog').get_by_role('button',name='Закрыть',exact=True).click()
        assert context.request.delete(args.url+f'/api/templates/{style["id"]}?revision={style["revision"]}').ok
        current=context.request.get(args.url+f'/api/projects/{pid}').json();assert current['brief']['name']==name
        trashed=context.request.delete(args.url+f'/api/projects/{pid}?revision={current["revision"]}').json()
        removed=context.request.delete(args.url+f'/api/projects/{pid}/permanent?revision={trashed["revision"]}')
        assert removed.ok and removed.json()['files_removed'];assert not errors,errors
        report={'url':args.url,'provider':context.request.get(args.url+'/api/health').json()['provider'],'topics':6,'search_across_topics':True,
                'pattern_generation_edit':True,'saved_style_move':True,'free_llm_design_route':True,'pdf_pages':3,'mobile_width':390,
                'fixtures_removed':True,'page_errors':errors}
        (output/'catalog-browser.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report),flush=True)
        browser.close()


if __name__=='__main__':main()
