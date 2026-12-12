"""Checkpointed page compilation through the existing pipeline and shared core."""
from app.canvas import CanvasContext
from app.page_composition import page_policy,PAGE_VERSION
from app.page_seed import seed
from app.typography_fonts import Registry,FontStore
from app.assets import AssetStore
from app.schemas import Slide
from app.composition_checkpoints import identity,verify_identity
from app.measured_composition import bounded_call
from app.design_system import profile_from_deck


async def compose_pages(store,project_id,brief,outline,provider,model,created_at,artifacts,session,checkpoint,progress):
    from app.typography_engine import choose
    deck=seed(project_id,brief,outline,provider,model,scenes=artifacts.get('visual'),created_at=created_at)
    if artifacts.get('plan'):
        for slide,planned in zip(deck.slides,artifacts['plan']['slides']):slide.source_chunk_ids=planned['source_ids']
    canvas=CanvasContext.from_presentation(deck);rules=page_policy(canvas,brief.typography_profile)
    artifacts['typography_fonts']=await bounded_call(Registry(store,project_id).bind,deck,rules,brief,artifacts.get('typography_fonts'))
    checkpoint()
    images=AssetStore(store).loader(project_id);fonts=FontStore(store).loader(project_id)
    partial=artifacts.setdefault('canvas_layout_partial',[])
    if len(partial)>len(deck.slides):raise ValueError('Page checkpoint exceeds its authoritative source')
    for index,source in enumerate(deck.slides):
        contract=identity(deck,source,policy=rules,phase='classic',position=index,preferred=source.composition,image_loader=images,font_loader=fonts)
        if index<len(partial):
            old=partial[index]
            if old['input']!=source.model_dump(mode='json'):raise ValueError('Page source checkpoint changed')
            verify_identity(old['shared_core_checkpoint'],contract)
            deck.slides[index]=Slide.model_validate(old['slide'],context={'canvas':canvas})
            continue
        result,report=await bounded_call(choose,deck,source,source.composition,profile_from_deck(deck),
            images,fonts,rules,measurement_session=session)
        deck.slides[index]=result
        partial.append({'input':source.model_dump(mode='json'),'slide':result.model_dump(mode='json'),'report':report,'shared_core_checkpoint':contract})
        progress(index+1,len(deck.slides));checkpoint()
    artifacts['composition_report']=[entry['report'] for entry in partial]
    artifacts['typography_policy']=rules.model_dump(mode='json')
    deck.generation.update(canvas_composition_policy=PAGE_VERSION,shared_composition_core_version='shared-measured-composition.v1')
    artifacts.pop('canvas_layout_partial',None)
    return deck
