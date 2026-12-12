"""Suffix replay for the offline experiment only. No job queue or production registration."""
from pathlib import Path
from app.canvas import CanvasContext
from app.composition_checkpoints import implementation_sha256, verify_identity
from app.composition_context import build_context, canonical, digest
from app.creative_toolkit import render_intent, VERSION
from app.declarative_compiler import binding_violations, connector_text_collisions
from app.measured_composition import bounded_call
from app.page_composition import page_policy
from app.preservation import raster_violations, violations
from app.schemas import Presentation, Slide


def signature():
    root = Path(__file__).parent
    names = ('creative_toolkit','creative_graphics','creative_replay','declarative_compiler',
             'declarative_strategy','declarative_contracts','declarative_plans')
    return digest(implementation_sha256().encode()+b''.join((root/(n+'.py')).read_bytes() for n in names))


async def compile_series(deck, intents, images, fonts, prefix, checkpoint):
    """The owner persists completed pages only. Reject changed inputs or damaged cache."""
    if len(intents)!=len(deck.slides) or len(prefix)>len(intents):
        raise ValueError('Unexpected creative prefix or plan length')
    canvas = CanvasContext.from_presentation(deck)
    implementation = signature()
    result = deck.model_copy(deep=True)
    source_hash = digest(canonical(deck.model_dump(mode='json')))
    for position,(source,intent) in enumerate(zip(deck.slides,intents)):
        context = build_context(deck,source,policy=page_policy(canvas),position=position,
                                image_loader=images,font_loader=fonts)
        key = dict(version=VERSION,implementation=implementation,deck=source_hash,position=position,
                   intent=intent.model_dump(),resources=context.resources.sha256)
        if position<len(prefix):
            entry = prefix[position]
            verify_identity(entry['key'],key)
            if digest(canonical(entry['slide']))!=entry['sha256']:
                raise ValueError('Damaged creative result')
            selected = Slide.model_validate(entry['slide'],context={'canvas':canvas})
            ids = {e.id for e in source.elements}
            filtered = selected.model_copy(update={'elements':[e for e in selected.elements if e.id in ids]})
            if (violations(source,filtered) or binding_violations(source,selected)
                    or raster_violations(selected,images) or connector_text_collisions(selected)):
                raise ValueError('Creative prefix no longer preserves source')
        else:
            compiled,_ = await bounded_call(render_intent,deck,intent,images,fonts,position)
            selected = compiled.slides[position]
            data = selected.model_dump(mode='json')
            entry = dict(key=key,slide=data,sha256=digest(canonical(data)))
            checkpoint([*prefix,entry])
            prefix.append(entry)
        result.slides[position] = selected
    result.schema_version = '1.20'
    return Presentation.model_validate_json(result.model_dump_json())
