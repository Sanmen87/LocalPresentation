"""Isolated real LM Studio acceptance from a fixed approved storyboard. No image calls."""
import socket
import threading
import time
from uuid import uuid4

import uvicorn
from playwright.sync_api import sync_playwright,expect
from starlette.staticfiles import StaticFiles
from pypdf import PdfReader
from app.core import Settings,write_json
from app.db import Project,Run
from app.main import create_app
from app.schemas import Storyboard
from adaptive_study import OUT,fixture
from art_images import check_idle


def main():
    check_idle()
    with socket.socket() as sock:
        if sock.connect_ex(('127.0.0.1',8189))==0:
            raise RuntimeError('Release Qwen before Gemma')
    folder=OUT/'browser'
    folder.mkdir(exist_ok=True,parents=True)
    data=folder/uuid4().hex
    url='http://127.0.0.1:18765'
    app=create_app(Settings(data_dir=data,provider='lmstudio',image_provider='mock',
                   lmstudio_model='google/gemma-4-12b',lmstudio_url='http://127.0.0.1:1234',
                   lmstudio_max_tokens=600,allowed_origins=[url],api_token=''))
    app.mount('/',StaticFiles(directory='frontend/dist',html=True))
    server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=18765,log_level='warning',access_log=False))
    thread=threading.Thread(target=server.run,daemon=True)
    thread.start()
    try:
        for _ in range(150):
            if server.started:
                break
            time.sleep(.1)
        assert server.started
        store=app.state.store
        _,b,o=fixture('business',2)
        b.style='editorial'
        b.template_id=None
        with store.session.begin() as s:
            row=Project(brief=b.model_dump(mode='json'),storyboard=Storyboard(outline=o,status='approved').model_dump(mode='json'))
            s.add(row)
            s.flush()
            pid=row.id
        store.mirror(pid)
        errors=[]
        with sync_playwright() as pw:
            browser=pw.chromium.launch()
            p=browser.new_page(viewport=dict(width=1480,height=1050),accept_downloads=True)
            p.on('pageerror',lambda e:errors.append(str(e)))
            p.set_default_timeout(60000)
            try:
                p.goto(url,wait_until='networkidle')
                p.get_by_text(b.name,exact=True).first.click()
                p.get_by_text('Добавить коллекцию Professional',exact=True).click()
                professional=p.get_by_role('button',name='Professional',exact=True)
                all_topics=p.get_by_role('button',name='Все темы',exact=True)
                professional.click()
                expect(p.locator('.design-preview-card')).to_have_count(5)
                expect(all_topics).to_have_attribute('aria-pressed','false')
                all_topics.click()
                expect(p.locator('.design-preview-card').nth(5)).to_be_visible()
                professional.click()
                p.get_by_text('Автоподбор по теме',exact=False).first.click()
                p.get_by_label('Выбирать рецепты через локальную модель').check()
                expect(p.locator('.design-preview-card .slide-artboard')).to_have_count(5,timeout=90000)
                p.wait_for_load_state('networkidle')
                p.screenshot(path=str(folder/'picker.png'),full_page=True)
                p.get_by_role('button',name='Создать дизайн',exact=True).click()
                expect(p.get_by_role('button',name='Добавить блок',exact=True)).to_be_visible(timeout=140000)
                p.screenshot(path=str(folder/'editor.png'),full_page=True)
                title=p.get_by_role('textbox',name='Заголовок',exact=True)
                title.fill('Проверено в браузере')
                p.get_by_role('button',name='Сохранить',exact=True).click()
                expect(p.get_by_text('Сохранено локально',exact=True)).to_be_visible(timeout=20000)
                p.reload(wait_until='networkidle')
                expect(p.get_by_role('textbox',name='Заголовок',exact=True)).to_have_value('Проверено в браузере')
                with p.expect_download() as download:
                    p.get_by_role('button',name='PDF',exact=True).click()
                download.value.save_as(folder/'edited.pdf')
                pdf=PdfReader(folder/'edited.pdf')
                assert len(pdf.pages)==len(o.slides)==5
                for index,(item,page) in enumerate(zip(o.slides,pdf.pages,strict=True)):
                    text=''.join(page.extract_text().split())
                    expected='Проверено в браузере' if index==0 else item.title
                    for line in (expected,*item.bullets):
                        assert ''.join(line.split()) in text,(index,line)
                    if index==0:
                        assert ''.join(item.title.split()) not in text
                assert not errors,errors
            finally:
                p.screenshot(path=str(folder/'last.png'))
                print(p.locator('body').inner_text()[:350],errors,flush=True)
                browser.close()
        with store.session() as s:
            run=s.query(Run).filter_by(project_id=pid).one()
            assert run.status=='completed' and run.provider=='lmstudio'
            assert run.artifacts['professional_plan']['sections']
            write_json(folder/'smoke.json',dict(run_id=run.id,plan=run.artifacts['professional_plan'],
                metrics=run.artifacts.get('metrics'),pages=run.artifacts['professional_pages'],errors=errors))
        print('Professional editor, real LM Studio, save, reload, PDF passed')
    finally:
        server.should_exit=True
        thread.join(35)


if __name__=='__main__':
    main()
