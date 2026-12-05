"""Portable typed styles and embedded local fonts; no executable template content."""
import base64
import hashlib
import json
from typing import Literal
from uuid import UUID, uuid4

from pydantic import Field
from sqlalchemy import func, select

from app.assets import AssetError
from app.core import atomic_write
from app.db import DesignTemplate, now
from app.fonts import normalize_font
from app.schemas import Schema, ShortText, TemplateCategory, TemplateSpec
from app.templates import TemplateStore, font_ids, summary, template_spec
from app.themes import all_layouts

MAX_PACKAGE=8*1024*1024


class PackageFont(Schema):
    id: UUID
    name: str=Field(min_length=1,max_length=200)
    sha256: str=Field(pattern=r'^[a-f0-9]{64}$')
    data: str=Field(max_length=7*1024*1024)


class TemplatePackage(Schema):
    format: Literal['lps-template']='lps-template'
    version: Literal['1.0']='1.0'
    name: ShortText
    description: str=Field(default='',max_length=1000)
    category: TemplateCategory='personal'
    spec: TemplateSpec
    fonts: list[PackageFont]=Field(default_factory=list,max_length=32)


def export_package(store,session,template_id):
    row=session.get(DesignTemplate,str(template_id))
    if row is None:raise KeyError('Template not found')
    library=TemplateStore(store);spec=template_spec(row);fonts=[]
    for fid in sorted(font_ids(spec)):
        metadata=row.fonts.get(fid)
        if not metadata:raise AssetError('Отсутствуют метаданные шрифта шаблона')
        try:data=(library.folder(row.id)/'fonts'/f'{UUID(fid)}.woff2').read_bytes()
        except OSError as error:raise AssetError('Файл шрифта шаблона не найден') from error
        if len(data)!=metadata['byte_size'] or hashlib.sha256(data).hexdigest()!=metadata['sha256']:raise AssetError('Шрифт шаблона повреждён')
        fonts.append(PackageFont(id=fid,name=metadata['name'],sha256=metadata['sha256'],data=base64.b64encode(data).decode()))
    result=TemplatePackage(name=row.name,description=row.description,category=row.category,spec=spec,fonts=fonts)
    if len(result.model_dump_json().encode())>MAX_PACKAGE:raise AssetError('Переносимый шаблон превышает 8 МиБ вместе со шрифтами')
    return result


def validate_package(package):
    if len(package.model_dump_json().encode())>MAX_PACKAGE:raise AssetError('Переносимый шаблон превышает 8 МиБ')
    refs=font_ids(package.spec);provided=[str(font.id) for font in package.fonts]
    if len(provided)!=len(set(provided)) or set(provided)!=refs:raise AssetError('Набор встроенных шрифтов не соответствует ссылкам шаблона')
    for layout in all_layouts(package.spec).values():
        ids=[e.element.id for e in layout.elements];nodes={b.element.id for b in layout.elements if b.element.kind!='connector'}
        if len(ids)!=len(set(ids)):raise AssetError('В макете повторяются идентификаторы блоков')
        for b in layout.elements:
            if b.slot in ('title','body','project','page','eyebrow') and b.element.kind!='text':raise AssetError('Текстовый слот должен содержать текстовый блок')
            if b.slot=='title' and b.element.role!='title':raise AssetError('Заголовочный слот должен иметь роль title')
            if b.slot=='image' and b.element.kind!='image':raise AssetError('Слот изображения должен содержать изображение')
            if b.element.kind=='image' and b.element.asset_id:raise AssetError('Шаблон не должен ссылаться на изображения чужого проекта')
            if b.element.kind=='connector' and (b.element.connector_from not in nodes or b.element.connector_to not in nodes):raise AssetError('Связь указывает на отсутствующий блок макета')
    normalized={}
    for font in package.fonts:
        try:data=base64.b64decode(font.data,validate=True)
        except ValueError as error:raise AssetError('Некорректное кодирование шрифта') from error
        if hashlib.sha256(data).hexdigest()!=font.sha256:raise AssetError('Контрольная сумма шрифта не совпадает')
        normalized[str(font.id)]=normalize_font(data,'font/woff2')
    return normalized


def import_package(store,session,package,normalized):
    if session.scalar(select(func.count()).select_from(DesignTemplate).where(DesignTemplate.builtin_key.is_(None)))>=100:raise AssetError('В библиотеке уже 100 пользовательских шаблонов')
    library=TemplateStore(store);tid=str(uuid4());fonts={}
    for font in package.fonts:
        fid=str(font.id);data,family=normalized[fid]
        atomic_write(library.folder(tid)/'fonts'/f'{UUID(fid)}.woff2',data)
        fonts[fid]={'id':fid,'name':font.name,'family':family,'byte_size':len(data),'sha256':hashlib.sha256(data).hexdigest(),'created_at':now()}
    spec=package.spec.model_copy(deep=True)
    if spec.source_provider!='mock':spec.source_provider='manual'
    row=DesignTemplate(id=tid,name=package.name,description=package.description,category=package.category,spec=spec.model_dump(mode='json'),fonts=fonts)
    session.add(row);session.flush();return summary(row)
