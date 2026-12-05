"""Opt-in real LM Studio lecture planning check in isolated storage."""
import argparse
import asyncio
import json
import os
import time
from pathlib import Path
from uuid import uuid4

from app.core import ROOT, Settings, write_json
from app.db import Project, Run, Store
from app.pipeline import Pipeline
from app.renderers.engine import export_pdf
from app.schemas import Brief, Presentation


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', action='store_true'); parser.add_argument('--source', type=Path)
    parser.add_argument('--slides', type=int, default=8); parser.add_argument('--context', type=int, default=16384)
    args = parser.parse_args()
    settings = Settings(provider='lmstudio', data_dir=ROOT / '.cache' / ('semantic-live-' + uuid4().hex))
    if not args.run:
        print('Use --run to call the installed local model. Storage is isolated.'); return
    source = args.source.read_text(encoding='utf-8') if args.source else '\n\n'.join([
        'Слайд 1. Доступ к ИИ\nДля начала нужны браузер, учётная запись и конкретная задача. На бесплатном тарифе могут действовать ограничения. Не сообщайте пароли в чате.',
        'Слайд 2. Формулировка задачи\nУкажите цель, аудиторию и формат ответа. Пример: составь план урока на 40 минут для начинающих. Обсудите результат с группой.',
        'Слайд 3. Проверка ответа\nМодель может ошибаться. Проверяйте факты по первоисточникам и не принимайте выдуманные ссылки. Демонстрация: сравните два ответа с официальной инструкцией.',
        'Слайд 4. Работа с документом\nРазбейте длинную лекцию на смысловые части. Сохраните примеры и оговорки. Итоговый текст должен соответствовать исходнику.',
        'Слайд 5. Практика и домашнее задание\nКаждый участник готовит запрос, проверяет ответ и отмечает исправления. Домашнее задание: подготовить собственный учебный пример и объяснить способ проверки.'
    ])
    brief = Brief(name='Semantic plan QA', topic='Составь учебную презентацию по лекции, сохрани примеры, демонстрации и домашние задания',
                  source_text=source, slide_count=args.slides, context_tokens=args.context, include_images=False)
    store = Store(settings.data_dir); store.migrate()
    with store.session.begin() as session:
        project = Project(brief=brief.model_dump(mode='json')); session.add(project); session.flush(); pid = project.id
    class ObservedPipeline(Pipeline):
        def update(self, run_id, **changes):
            if changes.get('stage'): print(json.dumps({'stage': changes['stage']}), flush=True)
            return super().update(run_id, **changes)
    pipeline = ObservedPipeline(store, settings); started = time.monotonic(); rid = pipeline.start(pid)
    await asyncio.gather(*pipeline.tasks.values())
    with store.session() as session:
        run = session.get(Run, rid); artifacts = run.artifacts
        write_json(ROOT / 'test-results/semantic-live-artifacts.json', artifacts)
        assert run.status == 'completed', run.error
        deck = Presentation.model_validate(session.get(Project, pid).presentation)
    assert len(deck.slides) == args.slides
    assert artifacts['plan']['coverage']['linked_chunks'] + len(artifacts['plan']['coverage']['omitted']) == artifacts['plan']['coverage']['total_chunks']
    assert all(s.source_chunk_ids for s in deck.slides)
    assert all(b['mode'] in ('semantic_plan', 'semantic_summary') for b in artifacts['source_material']['batches'])
    os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(ROOT / '.cache/ms-playwright'))
    (ROOT / 'test-results/semantic-live.pdf').write_bytes(await asyncio.to_thread(export_pdf, deck))
    report = {'slides': len(deck.slides), 'source_characters': len(source), 'context': args.context,
              'seconds': round(time.monotonic() - started, 2), 'coverage': artifacts['plan']['coverage'],
              'calls': len(artifacts.get('metrics', [])), 'release_warning': pipeline.resources.release_warning,
              'storage': str(settings.data_dir)}
    write_json(ROOT / 'test-results/semantic-live-check.json', report); print(json.dumps(report), flush=True)
    store.engine.dispose()


if __name__ == '__main__': asyncio.run(main())
