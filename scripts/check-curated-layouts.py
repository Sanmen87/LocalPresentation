"""Render every named curated layout and palette using real lecture text."""
import copy
import json
from uuid import UUID, uuid4

from app.catalog import catalog_rows, catalog_metadata
from app.core import ROOT, write_json
from app.schemas import AppliedTemplate, Brief, Outline, OutlineSlide, Presentation, TemplateSpec
from app.templates import compose_template
from app.backgrounds import effective_style
from app.renderers.engine import inspect_layout


def main():
    rows=[row for row in catalog_rows() if catalog_metadata()[row['builtin_key']]['catalog_collection']=='curated']
    source=ROOT/'test-results/visual-pilot-source.json'
    bullets=json.loads(source.read_text(encoding='utf-8'))['outline']['slides'][0]['bullets'] if source.exists() else ['Объясните ключевую мысль и покажите, как она связана с задачами вашей аудитории.','Добавьте проверенный пример из практики и обозначьте условия его применения.','Сформулируйте вывод и следующий шаг, который участники смогут выполнить самостоятельно.']
    names=['cover','content','closing','split_media','cards','columns','statement','section']
    count=0;issues=[];owners={}
    for row in rows:
        spec=TemplateSpec.model_validate(row['spec']);slides=[]
        for variant in [None,*(v.id for v in spec.variants)]:
            outline=Outline(slides=[OutlineSlide(title=row['name'],purpose='Authored layout QA',bullets=bullets,image_prompt='Optional illustration') for _ in names])
            brief=Brief(name=row['name'],topic='Catalog layout validation',slide_count=8,style='template',template_id=UUID(row['id']),template_variant=variant,include_images=True,layout_choices={i+1:name for i,name in enumerate(names)})
            deck=compose_template(str(uuid4()),brief,outline,'manual','authored-catalog',AppliedTemplate(template_id=UUID(row['id']),name=row['name'],spec=spec))
            for name,slide in zip(names,deck.slides):
                fixed=slide.model_copy(deep=True);fixed.background=slide.background or deck.theme.background;fixed.background_style=copy.deepcopy(effective_style(slide,deck.theme))
                slides.append(fixed)
                for e in fixed.elements: owners[str(e.id)]={'template':row['builtin_key'],'layout':name,'variant':variant or 'original'}
        combined=Presentation(project_id=uuid4(),title='Layout QA',theme=deck.theme,slides=slides)
        found=inspect_layout(combined);issues.extend([{**owners[item['element_id']],**item} for item in found]);count+=len(slides)
    report={'curated_templates':len(rows),'named_layouts':8,'palettes_per_template':5,'rendered_slides':count,'issues':issues}
    write_json(ROOT/'test-results/curated-layout-check.json',report)
    print(json.dumps(report,ensure_ascii=True),flush=True)
    assert not issues,'Measured text overflow in curated layouts'


if __name__=='__main__':main()
