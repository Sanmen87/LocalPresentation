"""One grammar choice, at most six existing spatial candidates, no extra inference."""
import hashlib,json
from app.art_direction import for_slide,digest
from app.typography_engine import checkpoint_hash as typography_hash,choose as typography_choose
from app.visual_grammar import augment,Compiler

def checkpoint_hash(slide,spec,profile,policy,art,director=None):
    value=typography_hash(slide,spec,profile,policy)+digest(art)
    if director:value+=json.dumps(director,sort_keys=True)
    return hashlib.sha256(value.encode()).hexdigest()

def choose(deck,slide,spec,profile,image_loader=None,font_loader=None,policy=None,capture=None,*,measurement_session=None):
    if deck.canvas:
        return typography_choose(deck,slide,spec,profile,image_loader,font_loader,policy,capture,measurement_session=measurement_session)
    from app.typography_contracts import TypographyPolicy
    policy=policy or TypographyPolicy.model_validate_json(deck.generation['typography_policy'])
    art=for_slide(deck,slide.id)
    if not art:raise ValueError('Artistic composition requires its frozen profile')
    from app.director_layout import context,prepare_spec,DirectorCompiler,decisions
    from app.deck_director import local
    director=context(deck);original_hash=checkpoint_hash(slide,spec,profile,policy,art,director)
    preflight=[]
    if director:spec,preflight=prepare_spec(deck,slide,spec)
    source,representation=augment(slide,spec,art,design=profile)
    compiler=DirectorCompiler(art,representation,deck,slide,local(deck,slide.id)) if director else Compiler(art,representation)
    compiler.image_loader=image_loader
    kwargs={'measurement_session':measurement_session} if measurement_session is not None else {}
    result,report=typography_choose(deck,source,spec,profile,image_loader,font_loader,policy,capture,extension=compiler,**kwargs)
    report.update(version='2.2',art_direction_version='1.0',input_sha256=original_hash,art_direction_sha256=digest(art),grammar=representation,grammar_request=spec.grammar.model_dump(mode='json'))
    if director:
        from app.visual_grammar import resolve
        report['grammar']=resolve(result,result.composition,art)
        report.update(deck_director_version='1.0',deck_visual_intent=local(deck,slide.id).model_dump(mode='json'),deck_deviations=decisions(local(deck,slide.id),result,report,preflight))
    return result,report
