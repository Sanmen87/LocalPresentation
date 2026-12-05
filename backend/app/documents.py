"""SQLite-owned documents, isolated extraction and recoverable file mirrors."""
import asyncio
import base64
import hashlib
import json
from pathlib import PureWindowsPath
import shutil
import subprocess
import sys
from typing import Annotated, Literal
from uuid import UUID, uuid4

import psutil
from pydantic import Field, StringConstraints, ValidationError
from sqlalchemy import func, select

from app.assets import AssetError
from app.core import atomic_write, write_json
from app.db import PendingFilePurge, ProjectFile
from app.schemas import Color, ReferenceSettings, Schema

MAX_FILE = 10 * 1024 * 1024
MAX_PROJECT_FILES = 64 * 1024 * 1024
MIMES = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.pdf': 'application/pdf',
         '.txt': 'text/plain', '.md': 'text/markdown', '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
         '.pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation'}
MIMES.update({'.svg':'image/svg+xml','.html':'text/html','.htm':'text/html','.css':'text/css'})


class Preview(Schema):
    page: int = Field(ge=1, le=200)
    media_type: Literal['image/jpeg']
    data: str = Field(max_length=1500000)
    palette: list[Color] = Field(max_length=6)


class ExtractedDocument(Schema):
    text: str = Field(max_length=200000)
    pages: int = Field(ge=0, le=200)
    previews: list[Preview] = Field(max_length=8)
    warnings: list[Annotated[str, StringConstraints(max_length=500)]] = Field(max_length=10)
    metadata: dict = Field(max_length=32)


def file_data(row, full=False):
    value = {key: getattr(row, key) for key in ('id', 'project_id', 'name', 'role', 'media_type', 'byte_size', 'sha256', 'settings', 'analysis', 'created_at')}
    value.update(pages=row.extracted['pages'], text_characters=len(row.extracted['text']), warnings=row.extracted['warnings'],
                 metadata=row.extracted.get('metadata',{}),
                 previews=[{k: p[k] for k in ('page', 'palette')} for p in row.extracted['previews']])
    if full: value['text'] = row.extracted['text']
    return value


async def extract_document(data, name, role):
    extension = PureWindowsPath(name).suffix.lower()
    allowed = ('.png', '.jpg', '.jpeg', '.webp', '.pdf', '.svg', '.html', '.htm', '.css', '.pptx') if role == 'reference' else ('.txt', '.md', '.pdf', '.docx', '.pptx')
    if extension not in allowed: raise AssetError('Формат не поддерживается для выбранного назначения файла')
    if not data or len(data) > MAX_FILE: raise AssetError('Файл должен быть не больше 10 МиБ')
    process = await asyncio.create_subprocess_exec(sys.executable, '-I', '-m', 'app.extraction_worker', stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, **({'creationflags': subprocess.CREATE_NO_WINDOW} if sys.platform == 'win32' else {}))
    payload = json.dumps({'extension': extension, 'role':role, 'data': base64.b64encode(data).decode()}).encode()
    exchange = asyncio.create_task(process.communicate(payload))
    descendants={}
    try:
        async with asyncio.timeout(35):
            while not exchange.done():
                try:
                    parent=psutil.Process(process.pid)
                    children=parent.children(recursive=True)
                    for child in children:descendants[child.pid]=child.create_time()
                    if len(children)>32 or sum(child.memory_info().rss for child in [parent,*children] if child.is_running()) > 768 * 1024 * 1024:
                        raise AssetError('Превышен лимит памяти при обработке документа')
                except psutil.NoSuchProcess: pass
                await asyncio.sleep(.05)
            output, _ = await exchange
        if process.returncode or len(output) > 20 * 1024 * 1024: raise AssetError('Не удалось безопасно обработать документ')
        reply = json.loads(output)
        if not reply.get('ok'): raise AssetError(reply.get('error', 'Не удалось прочитать файл'))
        return ExtractedDocument.model_validate(reply['result']).model_dump(mode='json'), MIMES[extension]
    except (ValueError, KeyError) as error:
        raise AssetError(str(error)[:500]) from error
    except TimeoutError as error:
        raise AssetError('Обработка документа превысила 35 секунд; уменьшите файл') from error
    finally:
        for pid,created in descendants.items():
            try:
                child=psutil.Process(pid)
                if child.create_time()==created:child.kill()
            except psutil.NoSuchProcess:pass
        try:
            for child in reversed(psutil.Process(process.pid).children(recursive=True)):
                try:child.kill()
                except psutil.NoSuchProcess:pass
        except psutil.NoSuchProcess:pass
        if process.returncode is None:
            process.kill(); await process.wait()
        if not exchange.done(): exchange.cancel()
        await asyncio.gather(exchange, return_exceptions=True)


class DocumentStore:
    def __init__(self, store): self.store = store

    def get(self, session, project_id, file_id):
        row = session.get(ProjectFile, str(file_id))
        if row is None or row.project_id != str(project_id): raise KeyError('Файл не найден в этом проекте')
        return row

    def create(self, session, project_id, name, role, content, extracted, media):
        count, used = session.execute(select(func.count(), func.coalesce(func.sum(ProjectFile.byte_size), 0)).where(ProjectFile.project_id == project_id)).one()
        # Include normalized previews in the quota, not only compressed originals.
        extra = len(json.dumps(extracted, ensure_ascii=False).encode())
        if count >= 32 or used + len(content) + extra > MAX_PROJECT_FILES: raise AssetError('Лимит проекта: 32 файла и 64 МиБ вместе с превью')
        row = ProjectFile(id=str(uuid4()), project_id=project_id, name=''.join(c for c in PureWindowsPath(name).name if ord(c) >= 32)[:200] or 'document',
            role=role, media_type=media, original=content, byte_size=len(content) + extra, sha256=hashlib.sha256(content).hexdigest(),
            extracted=extracted, settings=ReferenceSettings().model_dump(mode='json'))
        session.add(row); session.flush()
        return file_data(row)

    def recount(self, session, row):
        size = len(row.original) + len(json.dumps(row.extracted, ensure_ascii=False).encode()) + len(json.dumps(row.analysis, ensure_ascii=False).encode()) + len(json.dumps(row.settings, ensure_ascii=False).encode())
        used = session.scalar(select(func.coalesce(func.sum(ProjectFile.byte_size), 0)).where(ProjectFile.project_id == row.project_id, ProjectFile.id != row.id))
        if used + size > MAX_PROJECT_FILES: raise AssetError('Превышен лимит хранения файлов проекта: 64 МиБ')
        row.byte_size = size

    def preview(self, row, page):
        item = next((p for p in row.extracted['previews'] if p['page'] == page), None)
        if item is None: raise KeyError('Превью этой страницы отсутствует')
        return base64.b64decode(item['data']), item['media_type']

    def mirror(self, session, project_id):
        folder = self.store.project_dir(project_id) / 'files'
        project = self.store.project_dir(project_id)
        root = self.store.directory / 'projects'
        if root.is_symlink() or project.is_symlink() or folder.is_symlink() or project.resolve().parent != root.resolve() or folder.resolve().parent != project.resolve():
            raise OSError('Document mirror escapes the project folder')
        rows = list(session.scalars(select(ProjectFile).where(ProjectFile.project_id == project_id)))
        if not rows and not folder.exists(): return
        write_json(folder / 'index.json', [file_data(row) for row in rows])
        for row in rows:
            target = folder / str(UUID(row.id))
            if target.is_symlink() or target.resolve().parent != folder.resolve(): raise OSError('Document mirror path escapes project files')
            write_json(target / 'metadata.json', file_data(row, True))
            if not (target / 'original.bin').exists(): atomic_write(target / 'original.bin', row.original)
            for preview in row.extracted['previews']:
                path = target / f'page-{preview["page"]}.jpg'
                if not path.exists(): atomic_write(path, base64.b64decode(preview['data']))

    def purge(self):
        with self.store.session() as session: pending = [(row.id, row.project_id) for row in session.scalars(select(PendingFilePurge))]
        for fid, pid in pending:
            target = self.store.project_dir(str(UUID(pid))) / 'files' / str(UUID(fid))
            root = self.store.project_dir(str(UUID(pid))) / 'files'
            try:
                if root.is_symlink() or target.is_symlink() or root.resolve().parent != self.store.project_dir(pid).resolve() or target.resolve().parent != root.resolve():
                    raise OSError('File purge path escapes the project')
                shutil.rmtree(target, ignore_errors=False) if target.exists() else None
            except OSError: continue
            with self.store.session.begin() as session:
                row = session.get(PendingFilePurge, fid)
                if row: session.delete(row)
