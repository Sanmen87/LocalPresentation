"""One grammar choice, at most six existing spatial candidates, no extra inference."""
import hashlib
from app.art_direction import for_slide,digest
from app.typography_engine import checkpoint_hash as typography_hash,choose as typography_choose
from app.visual_grammar import augment,Compiler

def checkpoint_hash(slide,spec,profile,policy,art):
    return hashlib.sha256((typography_hash(slide,spec,profile,policy)+digest(art)).encode()).hexdigest()

def choose(deck,slide,spec,profile,image_loader=None,font_loader=None,policy=None,capture=None):
    from app.typography_contracts import TypographyPolicy
    policy=policy or TypographyPolicy.model_validate_json(deck.generation['typography_policy'])
    art=for_slide(deck,slide.id)
    if not art:raise ValueError('Artistic composition requires its frozen profile')
    original_hash=checkpoint_hash(slide,spec,profile,policy,art)
    source,representation=augment(slide,spec,art,design=profile)
    result,report=typography_choose(deck,source,spec,profile,image_loader,font_loader,policy,capture,extension=Compiler(art,representation))
    report.update(version='2.2',art_direction_version='1.0',input_sha256=original_hash,art_direction_sha256=digest(art),grammar=representation,grammar_request=spec.grammar.model_dump(mode='json'))
    return result,report
