from __future__ import annotations

import asyncio
import json
from time import perf_counter
from pathlib import Path
from typing import Protocol

import httpx
from pydantic import ValidationError

from app.core import Settings
from app.providers.errors import StructuredOutputError
from app.schemas import Brief, DesignPlan, ImagePrompt, Outline, OutlineSlide, StyleObservation
from app.providers.requests import check_design, check_outline, design_messages, design_schema, image_messages, outline_messages, outline_schema, regeneration_messages, repair_messages
from app.materials import SourceMaterial


class TextProvider(Protocol):
    name: str
    async def outline(self, brief: Brief, *, offset=0, total=None, previous_titles=None) -> Outline: ...
    async def design(self, brief: Brief, outline: Outline) -> DesignPlan: ...
    async def image_prompt(self, brief, request) -> ImagePrompt: ...
    async def regenerate(self, payload, instruction, schema, validate): ...
    async def release(self) -> None: ...
    async def planning(self, task, messages, schema, validate, *, json_schema=None): ...
    async def planned_outline(self, brief, messages) -> Outline: ...
    async def analyze_reference(self, data, mime, *, art_direction=False): ...
    async def review_slide(self, data, mime, payload): ...


def mock_deck_plan(task,payload):
    """Explicit demo data, never passed off as actual model reasoning."""
    rows=payload.get('slides',payload.get('slide_overview',[]))
    total=max(r['slide_position'] for r in rows)
    strategy=dict(storytelling_strategy='MOCK: introduce, explain, resolve',rhythm='progressive',
        diversity_rule='meaning_first',consistency_requirements='MOCK: preserve palette/fonts',
        media_strategy='MOCK: native elements first',sections=[dict(start=1,end=total,role='develop',reason='MOCK: demonstration section')])
    if task=='deck_strategy':return strategy
    values=[]
    for row in rows:
        position=row['slide_position'];title=row['title'].lower()
        role='process' if any(t in title for t in ('процесс','шаг','этап','process')) else 'comparison' if any(t in title for t in ('или','сравн',' vs ')) else 'explanation'
        family='process' if role=='process' else 'comparison' if role=='comparison' else 'text-only'
        role='cover' if position==1 else 'closing' if position==total and task=='deck_visual' else role
        if role in ('cover','closing'):family=role
        icons=[v['id'] for v in row.get('icon_shortlist',[])][:1]
        values.append(dict(slide_position=position,narrative_role=role,attention_target='diagram' if role=='process' else 'title',
            preferred_compositions=[family],preferred_grammar='auto',density='regular',visual_continuity='new_section' if position==1 else 'continue_previous_topic',
            design_reason='MOCK: purpose-based demonstration',icons=icons,
            resource=dict(kind='semantic_icons' if icons else 'typography_only',purpose='MOCK: semantic symbol' if icons else 'MOCK: approved text')))
    return dict(**strategy,slides=values) if task=='deck_visual' else dict(slides=values)


class MockProvider:
    name = "mock"

    async def tool_turn(self,messages,tools):
        """Explicit demo script, not a model's tool execution."""
        completed=[m for m in messages if m['role']=='tool'];names=[c['function']['name'] for m in messages for c in m.get('tool_calls',[])]
        request=next((m['content'] for m in messages if m['role']=='user' and isinstance(m['content'],str)),'')
        if 'get_slide' not in names:name,args='get_slide',{}
        elif 'add_image_block' not in names and any(w in request.lower() for w in ('фото','картин','изображ','photo','image')):name,args='add_image_block',{'prompt':'MOCK editorial photo of the subject, cohesive lighting','frame':'soft'}
        elif 'set_layout' not in names:name,args='set_layout',{'layout':'media_right' if 'add_image_block' in names else 'text'}
        elif 'render_preview' not in names or (names and names[-1] in ('set_layout','set_photo_frame')):name,args='render_preview',{}
        elif completed and 'overflows' in completed[-1]['content'] and json.loads(completed[-1]['content']).get('result',{}).get('overflows'):name,args='set_layout',{'layout':'media_bottom'}
        else:name,args='finish_proposal',{}
        return {'tool_calls':[{'id':f'mock-{len(completed)}','type':'function','function':{'name':name,'arguments':json.dumps(args)}}]}

    async def planning(self, task, messages, schema, validate, *, json_schema=None):
        payload = json.loads(messages[-1]['content'])
        if task in ('deck_visual','deck_strategy','deck_section'):
            data=mock_deck_plan(task,payload)
        elif task == 'visual':
            slide = payload['approved_slide']; bullets = slide['bullets']; title = slide['title'].lower()
            kind = 'comparison' if len(bullets) > 1 and any(w in title for w in (' vs ', 'против', 'или', 'сравн')) else 'process' if any(w in title for w in ('работает', 'процесс', 'шаг', 'принцип')) else 'callout' if any(w in title for w in ('безопас', 'важно', 'критич')) else 'cards' if len(bullets) >= 2 else 'text'
            count = 2 if kind == 'comparison' else len(bullets)
            nodes = [{'label': f'MOCK · {i + 1}', 'bullet_indices': [j for j in range(len(bullets)) if j % count == i]} for i in range(count)] if kind in ('comparison', 'cards') else [{'label': f'MOCK · этап {i + 1}', 'bullet_indices': []} for i in range(3)] if kind == 'process' else []
            data = {'kind': kind, 'reason': 'MOCK · демонстрационный выбор композиции', 'nodes': nodes,
                    'edges': [{'source': i, 'target': i + 1} for i in range(2)] if kind == 'process' else [],
                    'emphasis_index': 0, 'illustration': False, 'image_prompt': ''}
            if payload.get('photo_frames') and payload.get('allow_images'):
                from app.photo_frames import mock_hint
                frame=mock_hint(slide['title'])
                if frame and frame!='none':data.update(kind='text',nodes=[],edges=[],illustration=True,image_prompt='MOCK illustration: '+slide['title'],image_frame=frame,image_caption=slide['title'] if frame=='polaroid' and len(slide['title'])<=60 else '')
            if payload.get('design_context'):
                # Explicit MOCK demo exercises hybrid scenes without pretending
                # that keyword rules are model decisions.
                required=payload.get('image_policy')=='required'
                if required:data.update(kind=kind,nodes=nodes,edges=[{'source':i,'target':i+1} for i in range(2)] if kind=='process' else [],illustration=True,image_prompt='MOCK useful illustration: '+slide['title'],image_frame='soft',image_caption='')
                data['media_kind']='illustration' if data['illustration'] else 'none'
        elif task == 'composition':
            scene=payload['scene'];media=scene['illustration']
            kind=scene['kind'];family={'cards':'bento','comparison':'comparison','process':'process','callout':'hero-statement'}.get(kind,'media-right' if media else 'text-only')
            if kind=='text' and payload['position']==1:family='cover'
            elif kind=='text' and payload['position']==payload['total']:family='closing'
            data={'layout_family':family,'media_placement':'right' if media else 'none'}
            if payload.get('typography_profile'):data.update(version='2.1',emphasis_quote='')
            if payload.get('art_direction'):data.update(version='2.2',grammar={'representation':'auto','icons':[],'icon_purpose':'none'})
        elif task in ('analysis', 'reduce'):
            items = payload['source']; events = []
            groups = [items[i:i + max(1, (len(items) + 7) // 8)] for i in range(0, len(items), max(1, (len(items) + 7) // 8))]
            for group in groups:
                text = group[0].get('text', group[0].get('summary', ''))
                events.append({'title': 'MOCK · ' + text.strip()[:95], 'summary': 'MOCK · ' + text.strip()[:450],
                               'source_ids': [i['id'] for i in group], 'kind': 'topic', 'importance': 'high', 'must_keep': []})
            if task == 'reduce' and len(events) >= len(items):
                events = [{**events[0], 'source_ids': [i['id'] for i in items]}]
            data = {'events': events, 'omitted': []}
        elif task == 'count':
            data = {'count': max(payload['count_min'], min(payload['count_max'], payload['target'] if payload['mode'] == 'target' else len(payload['events']))), 'reason': 'MOCK · demonstration count'}
        else:
            events, slides = payload['events'], []
            by_id = {e['id']: e for e in events}
            for slot in payload['assigned_slots']:
                group = [by_id[eid] for eid in slot['event_ids']]
                slides.append({'title': group[0]['title'][:110] + f' · {slot["position"]}', 'message': group[0]['summary'][:300], 'purpose': 'MOCK · explanation', 'layout_hint': 'text'})
            data = {'slides': slides}
        result = schema.model_validate(data); validate(result)
        return result

    async def planned_outline(self, brief, messages):
        payload = json.loads(messages[-1]['content'])
        result = await self.outline(brief, offset=payload['slide_offset'], total=payload['total_slides'])
        for slide, planned in zip(result.slides, payload.get('current_plan', [])):
            slide.title = planned['title']; slide.purpose = planned['message']
        return result

    async def outline(self, brief: Brief, *, offset=0, total=None, previous_titles=None) -> Outline:
        await asyncio.sleep(0.15)
        ru = brief.language == "ru"
        topic = brief.topic[:105]
        titles = ([topic, "Почему это важно", "От идеи к действию", "Ключевые направления", "План реализации", "Что потребуется", "Ожидаемые изменения", "Как оценить результат", "Возможные ограничения", "Следующие шаги", "Вопросы для обсуждения", "Итоги"] if ru else
                  [topic, "Why it matters", "From idea to action", "Key directions", "Implementation plan", "What we need", "Expected changes", "Measuring outcomes", "Constraints", "Next steps", "Discussion", "Conclusion"])
        total = total or brief.slide_count
        titles = [titles[i % len(titles)] + (f" · {i + 1}" if i >= len(titles) else "") for i in range(offset, offset + brief.slide_count)]
        material = SourceMaterial(brief, total)
        if material.aligned:
            titles = [m[2][:120] for m in material.headings[offset:offset + brief.slide_count]]
        elif offset + brief.slide_count == total and total > 1:
            titles[-1] = "Обсудим следующий шаг" if ru else "Let's take the next step"
        slides = []
        for index, title in enumerate(titles):
            bullets = ([f"Тема: {topic[:145]}", f"Аудитория: {brief.audience[:140]}"] if index == 0 else
                       [f"Определите цель: {title.lower()[:135]}", "Добавьте проверенные данные и примеры", "Согласуйте решение с участниками"])
            if not ru:
                bullets = [f"Topic: {topic[:145]}", f"Audience: {brief.audience[:140]}"] if index == 0 else [f"Define the goal: {title.lower()[:135]}", "Add verified data and examples", "Agree on the next action"]
            slides.append(OutlineSlide(title=title, purpose="Демонстрационная структура" if ru else "Demonstration outline", bullets=bullets, image_prompt=f"MOCK prompt: editorial illustration about {title}, balanced composition, soft natural lighting, muted colors, no text or logos" if brief.include_images else "", notes="MOCK: это шаблонные тезисы, а не результат исследования. Замените их своими материалами." if ru else "MOCK: template content, not research. Replace with your own material."))
        return Outline(slides=slides)

    async def analyze_reference(self, data, mime, *, art_direction=False):
        return StyleObservation.model_validate({'palette': {'background': '#F4F7FA', 'foreground': '#20354A', 'accent': '#337EB8', 'surface': '#E4EDF5', 'font': 'Arial'},
            'typography': 'MOCK · Крупный заголовок и короткие подписи', 'composition': 'MOCK · Текст слева, иллюстрация справа, свободные поля',
            'image_style': 'MOCK · Плоская иллюстрация', 'art_direction': __import__('app.art_contracts',fromlist=['ArtObservation']).ArtObservation().model_dump() if art_direction else None, 'density': 'airy', 'caveats': 'MOCK: демонстрационный результат; изображение не анализировалось моделью'})

    async def review_slide(self, data, mime, payload):
        from app.visual import VisualReview
        return VisualReview(issues=[], summary='MOCK · Изображение не проверялось моделью; демонстрационный отчёт')

    async def design(self, brief, outline, *, style_context=None):
        from app.backgrounds import soft_corners
        from app.providers.requests import decorations_forbidden, gradient_requested
        layout = {"title": {"x": 72, "y": 90, "width": 1100, "height": 160, "font_size": 48, "weight": 700, "color": "#182B42"},
                  "body": {"x": 72, "y": 290, "width": 650 if brief.include_images else 1100, "height": 310, "font_size": 26, "color": "#182B42"},
                  "image": {"x": 800, "y": 290, "width": 400, "height": 310} if brief.include_images else None,
                  "decorations": [{"x": 72, "y": 64, "width": 100, "height": 6, "fill": "#B54D30", "radius": 3}]}
        if decorations_forbidden(brief): layout['decorations'] = []
        return DesignPlan.model_validate({"name": "MOCK · design demonstration", "palette": {"background": "#FFF9F0", "background_style": soft_corners() if gradient_requested(brief) else None, "foreground": "#182B42", "accent": "#B54D30", "surface": "#EDE4D9", "font": "Georgia"},
                                          "cover": layout, "content": layout, "closing": layout})

    async def image_prompt(self, brief, request):
        return ImagePrompt(prompt=f"MOCK prompt: illustration for {request.slide_title}, {request.instruction[:500]}, soft lighting, editorial composition, no text or logos")

    async def regenerate(self, payload, instruction, schema, validate):
        from app.schemas import ElementPatch
        await asyncio.sleep(0.15)
        if schema is OutlineSlide:
            data = {**payload['selected'], 'title': f'MOCK · {instruction}'[:120], 'notes': 'MOCK: demonstration text rewrite'}
        elif schema is ElementPatch:
            target = payload["selected"]
            data = {"text": f"MOCK · {instruction}"[:120 if target["role"] == "title" else 600]} if target["kind"] == "text" else {"fill": "#967353"} if target["kind"] == "shape" else {"image_prompt": f"MOCK prompt: {instruction}, editorial illustration, no text or logos"[:2000]}
            if target['kind']=='image' and payload.get('photo_frames'):
                from app.photo_frames import mock_hint
                frame=mock_hint(instruction)
                if frame is not None:data={'photo_frame':frame}
        else:
            index = next((b["index"] for b in payload["blocks"] if b["kind"] == "text" and b["role"] == "body"), None)
            data = {"title": f"MOCK · {instruction}"[:120], "notes": "MOCK: demonstration scoped regeneration", "changes": [{"index": index, "patch": {"text": "MOCK · " + instruction[:550]}}] if index is not None else []}
        result = schema.model_validate(data); validate(result)
        return result

    async def release(self):
        return None


class OllamaProvider:
    name = "ollama"

    def __init__(self, settings: Settings):
        self.settings = settings
        self.unload_verified: bool | None = None

    async def _structured(self, messages, schema, validate=None, *, json_schema=None, repair=None):
        original = list(messages)
        if not self.settings.ollama_model:
            raise ValueError("Set LPS_OLLAMA_MODEL to an already installed model; automatic downloads are disabled")
        async with httpx.AsyncClient(base_url=self.settings.ollama_url, timeout=self.settings.inference_timeout, trust_env=False) as client:
            tags = await client.get("/api/tags"); tags.raise_for_status()
            installed = {item["name"] for item in tags.json().get("models", [])}
            model = self.settings.ollama_model
            if model not in installed and f"{model}:latest" not in installed:
                raise ValueError("Configured model is not installed in Ollama; install it explicitly before generation")
            for attempt in range(self.settings.max_attempts):
                started = perf_counter()
                response = await client.post("/api/chat", json={"model": model, "messages": messages, "stream": False, "format": json_schema or schema.model_json_schema(), "keep_alive": "2m", "options": {"temperature": 0.3, "num_ctx": self.settings.ollama_context_length, "num_predict": min(4096, self.settings.ollama_context_length - 1024)}})
                response.raise_for_status()
                from app.providers.metrics import record
                data = response.json()
                usage = {'prompt_tokens': data.get('prompt_eval_count'), 'completion_tokens': data.get('eval_count')}
                if all(value is not None for value in usage.values()): usage['total_tokens'] = sum(usage.values())
                record(schema.__name__, attempt, started, usage, finish=data.get('done_reason'))
                raw = response.json().get("message", {}).get("content", "")
                try:
                    result = schema.model_validate_json(raw)
                    if validate:
                        validate(result)
                    return result
                except (ValidationError, ValueError) as error:
                    if attempt + 1 == self.settings.max_attempts:
                        raise StructuredOutputError("Ollama returned invalid structured output after repair attempts") from error
                    messages = (repair or repair_messages)(original, raw, error, self.settings.ollama_context_length, 4096)
        raise RuntimeError("No valid structured response")

    async def outline(self, brief: Brief, *, offset=0, total=None, previous_titles=None) -> Outline:
        return await self._structured(outline_messages(brief, offset, total, previous_titles, self.settings.ollama_context_length), Outline, lambda result: check_outline(brief, result), json_schema=outline_schema(brief.slide_count))

    async def planning(self, task, messages, schema, validate, *, json_schema=None):
        from app.planning import planning_repair
        return await self._structured(messages, schema, validate, json_schema=json_schema, repair=lambda *args: planning_repair(task, *args))

    async def planned_outline(self, brief, messages):
        return await self._structured(messages, Outline, lambda result: check_outline(brief, result), json_schema=outline_schema(brief.slide_count))

    async def analyze_reference(self, data, mime, *, art_direction=False):
        raise ValueError('Анализ референсов доступен через LM Studio с vision-моделью или в явном MOCK-режиме')

    async def design(self, brief, outline, *, style_context=None):
        return await self._structured(design_messages(brief, outline, style_context), DesignPlan, lambda result: check_design(brief, result), json_schema=design_schema(brief))

    async def image_prompt(self, brief, request):
        return await self._structured(image_messages(brief, request), ImagePrompt)

    async def regenerate(self, payload, instruction, schema, validate):
        from app.providers.requests import regeneration_schema
        return await self._structured(regeneration_messages(payload, instruction), schema, validate,json_schema=regeneration_schema(schema,payload,instruction))

    async def tool_turn(self,messages,tools):
        # Ollama receives the same bounded authored tool definitions; no MCP,
        # model installation or user-owned residency changes are performed.
        normalized=[]
        for m in messages:
            value={**m}
            if value.get('tool_calls'):
                value['tool_calls']=[{**c,'function':{**c['function'],'arguments':json.loads(c['function']['arguments']) if isinstance(c['function']['arguments'],str) else c['function']['arguments']}} for c in value['tool_calls']]
            normalized.append(value)
        async with httpx.AsyncClient(base_url=self.settings.ollama_url,timeout=self.settings.inference_timeout,trust_env=False) as client:
            response=await client.post('/api/chat',json={'model':self.settings.ollama_model,'messages':normalized,'tools':tools,'stream':False,'options':{'num_ctx':self.settings.ollama_context_length,'num_predict':1536,'temperature':.2}})
            response.raise_for_status();message=response.json().get('message') or {}
            for i,call in enumerate(message.get('tool_calls') or []):
                call.setdefault('id',f'ollama-{len(messages)}-{i}');call.setdefault('type','function')
                if not isinstance(call['function']['arguments'],str):call['function']['arguments']=json.dumps(call['function']['arguments'])
            return message

    async def release(self):
        async with httpx.AsyncClient(base_url=self.settings.ollama_url, timeout=10, trust_env=False) as client:
            response = await client.post("/api/generate", json={"model": self.settings.ollama_model, "keep_alive": 0})
            response.raise_for_status()
            self.unload_verified = False
            for _ in range(5):
                resident = await client.get("/api/ps")
                resident.raise_for_status()
                names = {m["name"] for m in resident.json().get("models", [])}
                if self.settings.ollama_model not in names and self.settings.ollama_model + ":latest" not in names:
                    self.unload_verified = True
                    return
                await asyncio.sleep(0.3)


class ProviderRegistry:
    def __init__(self, settings: Settings):
        from app.providers.lmstudio import LMStudioProvider
        self.providers: dict[str, TextProvider] = {
            "mock": MockProvider(), "ollama": OllamaProvider(settings), "lmstudio": LMStudioProvider(settings),
        }

    def get(self, name: str, context_length: int | None = None) -> TextProvider:
        if name not in self.providers:
            raise ValueError(f"Unavailable text provider: {name}")
        provider = self.providers[name]
        if context_length is not None:
            from app.providers.lmstudio import LMStudioProvider
            if isinstance(provider, LMStudioProvider) and context_length != provider.settings.lmstudio_context_length:
                return LMStudioProvider(provider.settings.model_copy(update={"lmstudio_context_length": context_length}))
            if isinstance(provider, OllamaProvider) and context_length != provider.settings.ollama_context_length:
                return OllamaProvider(provider.settings.model_copy(update={"ollama_context_length": context_length}))
        return provider
