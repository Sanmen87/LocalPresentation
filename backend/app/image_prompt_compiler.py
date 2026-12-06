"""Deterministic provider-aware compilation; canonical text is immutable input."""
import hashlib,re
from app.image_contracts import VisualAssignment

def sha(value):return hashlib.sha256(value.encode('utf-8')).hexdigest()

def compile_prompt(parameters,descriptor,design=None,art=None,imagery=None,composition=''):
    canonical=parameters.prompt;parts=[canonical];changes=[]
    canonical_medium=bool(re.search(r'photograph|photorealis|illustration|3d render|product render',canonical,re.I))
    canonical_light=bool(re.search(r'natural light|daylight|studio light|dramatic light|soft light|rim light',canonical,re.I))
    canonical_position=bool(re.search(r'\b(left|right|cent(?:er|re)(?:d)?)\b',canonical,re.I))
    assignment=parameters.visual_assignment
    if assignment:
        assignment=VisualAssignment.model_validate(assignment)
        lower=canonical.casefold();objects=[]
        names=['zero','one','two','three','four','five','six','seven','eight','nine','ten','eleven','twelve','thirteen','fourteen','fifteen','sixteen','seventeen','eighteen','nineteen','twenty']
        for obj in assignment.objects:
            if obj.evidence.casefold() not in lower or obj.name.casefold() not in obj.evidence.casefold():raise ValueError('Visual object names/evidence must quote the canonical prompt; review a canonical change explicitly first')
            count=''
            if obj.count is not None:
                if not obj.count_evidence or obj.count_evidence.casefold() not in lower:raise ValueError('Object count requires canonical evidence')
                proof=obj.count_evidence.casefold()
                aliases=[str(obj.count),names[obj.count]]+(['single'] if obj.count==1 else [])
                if obj.name.casefold() not in proof or not re.search(r'\b(?:'+'|'.join(aliases)+r')\b',proof):raise ValueError('Object count must be explicitly bound to its named subject in the canonical prompt')
                other=[str(n) for n in range(1,21) if n!=obj.count]+[names[n] for n in range(1,21) if n!=obj.count]
                if re.search(r'\b(?:'+'|'.join(other)+r')\b',proof):raise ValueError('Ambiguous count evidence contains different subject counts; quote a smaller explicit phrase')
                count=f'exactly {obj.count}: '
            objects.append(count+obj.evidence)
        relations=[]
        for rel in assignment.relations:
            if rel.evidence.casefold() not in lower:raise ValueError('Spatial relation must quote the canonical prompt')
            relations.append(rel.evidence)
        if any(action.casefold() not in lower for action in assignment.actions):raise ValueError('Action must quote the canonical prompt')
        if objects:parts.append('Required subjects (preserve their specified count): '+'; '.join(objects))
        if relations:parts.append('Required spatial relationships: '+'; '.join(relations))
        if assignment.actions:parts.append('Required actions: '+'; '.join(assignment.actions))
        if assignment.meaning:
            if assignment.meaning.casefold() not in lower:raise ValueError('Visual meaning must be supported by the canonical prompt')
            parts.append('Visual purpose: '+assignment.meaning)
        if assignment.medium!='inherit' and not canonical_medium:parts.append('Artistic medium: '+assignment.medium.replace('_',' '))
        if assignment.lighting!='inherit' and not canonical_light:parts.append('Lighting: '+assignment.lighting.replace('_',' '))
        if assignment.subject_position!='inherit' and not canonical_position:parts.append('Main subject position: '+assignment.subject_position)
        if assignment.background=='transparent' or assignment.purpose!='illustration':
            if not descriptor.native_alpha:raise ValueError('Selected provider cannot create native-alpha assets')
            parts.append('Deliver all specified subjects as a complete isolated asset with a genuine transparent alpha background. Preserve all object counts and relations. No painted backdrop, checkerboard, floor, decorative photo frame, lettering or baked shadow. Leave breathing room around the silhouette.')
        elif assignment.background=='solid':parts.append('Use a clean uniform background consistent with the supplied palette.')
        changes.append(dict(reason='Explicit evidence-bound visual assignment; no substitute subjects',assignment=assignment.model_dump(mode='json'),canonical_style_priority=dict(medium=canonical_medium,lighting=canonical_light,position=canonical_position)))
    if parameters.palette_mode=='template':
        if design:
            colors=design.get('colors',{})
            parts.append('Presentation palette: surroundings '+str(colors.get('background',''))+', secondary accessories/accent '+str(colors.get('accent',''))+'. Keep natural material/skin/plant colors; do not replace the required objects with decoration.')
            changes.append(dict(reason='Approved template palette applied to surroundings and accents'))
        if art:
            explicit_medium=canonical_medium or bool(assignment and assignment.medium!='inherit')
            explicit_light=canonical_light or bool(assignment and assignment.lighting!='inherit')
            terms=[art.get(k,'') for k in ('imagery_medium','imagery_lighting','imagery_saturation') if not (k=='imagery_medium' and explicit_medium or k=='imagery_lighting' and explicit_light)]
            terms=[str(t) for t in terms if t]
            if terms:parts.append('Series treatment: '+', '.join(terms)+'. No text, logo, watermark, painted frame or caption.')
            changes.append(dict(reason='Frozen artistic treatment; explicit canonical medium/lighting take priority',canonical_medium_preserved=explicit_medium,canonical_lighting_preserved=explicit_light))
        if composition:
            parts.append(composition)
            changes.append(dict(reason='Measured slide placement/crop requirements'))
    effective='\n\n'.join(parts)
    if len(effective)>3000:raise ValueError('Effective prompt exceeds the bounded workflow; shorten added requirements explicitly. Canonical text was not truncated.')
    return effective,dict(version='1.0',provider_id=descriptor.id,canonical_sha256=sha(canonical),effective_sha256=sha(effective),canonical_unchanged=True,changed=effective!=canonical,transformations=changes,
        capabilities=dict(native_alpha=descriptor.native_alpha,negative_prompt=descriptor.negative_prompt),
        note='Subject/count/relationship compliance must be evaluated on actual output pixels, not inferred from the prompt')
