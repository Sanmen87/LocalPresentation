"""Independent stress case for the five systems. Preserve refusals as well as successes."""
import argparse
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from PIL import Image, ImageDraw
from pypdf import PdfReader

from app.adaptive import prepare, bind, page, finish
from app.adaptive_director import authored
from app.core import write_json
from app.professional_collection import collection
from app.renderers.engine import export_pdf, inspect_layout, render_html, rendered_page
from app.schemas import Brief, Outline

DENSE = Outline(slides=[
    dict(title='Как проверить качество измерений после восстановления связи',
         purpose='Задача полевой группы',
         bullets=['Перед синхронизацией сопоставьте журнал станции и локальную копию наблюдений.']),
    dict(title='Три этапа проверки наблюдений на автономной станции',
         purpose='Последовательность обработки после длительного перерыва',
         bullets=[
             'Сверьте время последнего измерения на датчике и в журнале. Если часовые пояса различаются, сохраните исходное время вместе с поправкой.',
             'Сопоставьте идентификаторы станций и серийные номера датчиков. При замене прибора разделите ряд наблюдений на два интервала.',
             'Перед передачей проверьте пропуски и повторные записи. Спорные значения отметьте для ручной проверки, сохранив исходные показания.',
         ]),
    dict(title='Передача результатов',
         purpose='Заключительное действие',
         bullets=['Отправьте журнал вместе с перечнем расхождений.']),
])


def run(root):
    root.mkdir(exist_ok=False, parents=True)
    records = {}
    write_json(root / 'approved.json', DENSE.model_dump(mode='json'))
    packages = collection()
    sheet = Image.new('RGB', (1600, 3 * 485), '#e8edeb')
    labels = ImageDraw.Draw(sheet)
    for i, package in enumerate(packages):
        key = package.spec.professional.key
        pid = uuid5(NAMESPACE_URL, key)
        brief = Brief(name=package.name, topic=DENSE.slides[0].title, slide_count=3,
                      template_id=pid, style='template', include_images=False)
        choices = authored(package.spec, brief, DENSE)
        deck, spec, _ = prepare(pid, brief, DENSE, package.spec, choices)
        fonts = bind(deck, spec, brief)
        x, y = (i % 2)*800 + 8, (i // 2)*485 + 28
        labels.text((x, y-20), key, fill='black')
        record = records[key] = dict(requested=choices[1].model_dump())
        try:
            slide, report = page(deck, spec, brief, DENSE, 1, choices[1], fonts=fonts)
        except ValueError as exc:
            record['rejected'] = str(exc)
            labels.text((x, y+20), 'Rejected by layout checks', fill='black')
            continue
        record.update(actual=report['actual'], fallback=report['fallback'], seconds=report['seconds'])
        result = finish(deck, [slide], [report])
        assert not inspect_layout(result, None, fonts)
        file = root / key
        file.with_suffix('.json').write_text(result.model_dump_json(), encoding='utf8')
        pdf = file.with_suffix('.pdf')
        pdf.write_bytes(export_pdf(result, None, fonts))
        extracted = ''.join(PdfReader(pdf).pages[0].extract_text().split())
        for s in [slide.title, *DENSE.slides[1].bullets]:
            assert ''.join(s.split()) in extracted, (key, s)
        with rendered_page(render_html(result, None, fonts)) as browser:
            png = file.with_suffix('.png')
            browser.locator('.slide').screenshot(path=str(png))
        with Image.open(png) as bitmap:
            sheet.paste(bitmap.resize((784, 441), Image.Resampling.LANCZOS), (x, y))
    write_json(root / 'reports.json', records)
    sheet.save(root / 'sheet.png')
    if any('rejected' in row for row in records.values()):
        raise SystemExit('Some pages rejected, inspect reports.json')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('out', type=Path)
    run(parser.parse_args().out)
