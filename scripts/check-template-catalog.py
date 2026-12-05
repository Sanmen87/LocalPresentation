"""Render all authored base styles without inference or user project mutations."""
import copy
import html
import json
from io import BytesIO
from uuid import UUID, uuid4
from pypdf import PdfReader, PdfWriter

from app.backgrounds import effective_style
from app.core import ROOT, write_json
from app.renderers.engine import export_pdf, inspect_layout, render_html, rendered_page
from app.schemas import AppliedTemplate, Brief, Outline, OutlineSlide, Presentation, TemplateSpec
from app.templates import compose_template
from app.catalog import catalog_rows


def main():
    rows=catalog_rows()
    output=ROOT/'test-results';output.mkdir(exist_ok=True)
    cards=[];slides=[];common_css=None
    for row in rows:
        spec=TemplateSpec.model_validate(row['spec'])
        images=all(any(block.slot=='image' for block in layout.elements) for layout in (spec.cover,spec.content,spec.closing))
        brief=Brief(name=row['name'],topic='Образец базового оформления',slide_count=3,style='template',template_id=UUID(row['id']),include_images=images)
        outline=Outline(slides=[OutlineSlide(title=title,purpose='Authored catalog sample',bullets=['Определите цель и ключевую мысль','Добавьте примеры и проверенные данные','Подведите итог и предложите следующий шаг'],image_prompt='Pending editorial illustration') for title in (row['name'],'Основной материал','Главный вывод')])
        deck=compose_template(str(uuid4()),brief,outline,'manual','authored-catalog',AppliedTemplate(template_id=UUID(row['id']),name=row['name'],spec=spec))
        standalone=render_html(deck)
        if common_css is None:common_css=standalone.split('<style>')[1].split('</style>')[0]
        section=standalone.split('<section ',1)[1].split('</section>',1)[0]
        cards.append(f'<article><h2>{html.escape(row["name"])}</h2><div class="thumb"><section {section}</section></div></article>')
        for slide in deck.slides:
            fixed=slide.model_copy(deep=True)
            fixed.background=slide.background or deck.theme.background
            fixed.background_style=copy.deepcopy(effective_style(slide,deck.theme))
            for element in fixed.elements:
                if element.kind=='text':element.font_family=element.font_family or deck.theme.font
            slides.append(fixed)
    writer=PdfWriter();issues=[]
    # Catalog QA may exceed the application's 100-slide presentation bound.
    # Keep every validated IR deck within that bound, merge only final PDFs.
    for offset in range(0,len(slides),90):
        combined=Presentation(project_id=uuid4(),title='Базовые шаблоны — образцы',language='ru',theme=deck.theme,slides=slides[offset:offset+90],generation={'provider':'manual','model':'authored-catalog'})
        issues.extend(inspect_layout(combined))
        writer.append(BytesIO(export_pdf(combined)))
    assert not issues,issues
    expected_pages=len(rows)*3
    pdf_buffer=BytesIO();writer.write(pdf_buffer);pdf=pdf_buffer.getvalue();assert len(PdfReader(BytesIO(pdf)).pages)==expected_pages
    (output/'catalog-samples.pdf').write_bytes(pdf)
    gallery='<html><head><meta charset="utf-8"><style>'+common_css+'''
    html,body {width:1280px;background:#F3F4F2;color:#25332B;font-family:Arial;}
    .gallery {display:grid;grid-template-columns:repeat(3,384px);gap:22px;padding:24px;}
    article {width:384px;} h2 {font-size:16px;margin:0 0 8px;}
    .thumb {width:384px;height:216px;overflow:hidden;border:1px solid #D9DED8;}
    .thumb .slide {transform:scale(.3);transform-origin:top left;margin:0;}
    </style></head><body><main class="gallery">'''+''.join(cards)+'</main></body></html>'
    (output/'catalog-previews.html').write_text(gallery,encoding='utf-8')
    with rendered_page(gallery) as page:page.screenshot(path=str(output/'catalog-previews.png'),full_page=True)
    report={'authored_templates':len(rows),'sample_slides':len(slides),'pdf_pages':expected_pages,'text_overflow':issues,'external_calls':False}
    write_json(output/'catalog-render-check.json',report);print(json.dumps(report),flush=True)


if __name__=='__main__':main()
