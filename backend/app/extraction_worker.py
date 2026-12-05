"""Fixed, bounded document parser. No document code, macros, URLs or fonts run."""
import base64
from contextlib import closing
from io import BytesIO
import json
import math
from pathlib import PurePosixPath
import re
import socket
import sys
import zipfile

from defusedxml.ElementTree import fromstring
from PIL import Image

from app.assets import normalize_image

MAX_TEXT = 200000


def thumbnail(data, mime, page=1):
    normalized, media, _, _ = normalize_image(data, mime)
    with Image.open(BytesIO(normalized)) as image:
        image.thumbnail((1280, 960))
        background = Image.new('RGB', image.size, 'white')
        if image.mode == 'RGBA': background.paste(image, mask=image.getchannel('A'))
        else: background.paste(image.convert('RGB'))
        output = BytesIO(); background.save(output, 'JPEG', quality=82)
        colors = background.resize((128, 128)).quantize(colors=6).convert('RGB').getcolors(16384) or []
        palette = ['#%02X%02X%02X' % color for _, color in sorted(colors, reverse=True)[:6]]
    return {'page': page, 'media_type': 'image/jpeg', 'data': base64.b64encode(output.getvalue()).decode(), 'palette': palette}


def xml(data):
    return fromstring(data, forbid_dtd=True, forbid_entities=True, forbid_external=True)


def extract(data, extension, role='source'):
    result = {'text': '', 'pages': 0, 'previews': [], 'warnings': [], 'metadata': {}}
    if extension in ('.png', '.jpg', '.jpeg', '.webp'):
        mime = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp'}[extension]
        result['previews'] = [thumbnail(data, mime)]; result['pages'] = 1
    elif extension in ('.svg','.html','.htm','.css'):
        from app.passive_references import render_markup
        image,text,diagnostics=render_markup(data,extension)
        result.update(text=text,pages=1,previews=[thumbnail(image,'image/png')],warnings=diagnostics,metadata={'preview_mode':'passive_markup','scripts':False,'external_resources':False})
    elif extension in ('.txt', '.md'):
        try: text = data.decode('utf-8-sig')
        except UnicodeDecodeError: text = data.decode('cp1251')
        if '\x00' in text or any(ord(c) < 9 for c in text): raise ValueError('Файл не является текстовым документом')
        result['text'] = text
    elif extension == '.pdf':
        import pypdfium2 as pdfium
        if not data.startswith(b'%PDF-'): raise ValueError('Содержимое файла не соответствует PDF')
        with pdfium.PdfDocument(data) as document:
            count = len(document)
            if not 1 <= count <= 200: raise ValueError('PDF должен содержать от 1 до 200 страниц')
            result['pages'] = count
            sample = {round(i * (count - 1) / min(7, count - 1)) for i in range(min(8, count))} if count > 1 else {0}
            parts = []; size = 0
            for index in range(count):
                with closing(document[index]) as page:
                    with closing(page.get_textpage()) as textpage: text = textpage.get_text_range()
                    size += len(text) + 32
                    if size > MAX_TEXT: raise ValueError('Извлечённый текст превышает 200 000 символов')
                    if text.strip(): parts.append(f'Страница {index + 1}\n{text}')
                    if index in sample:
                        width, height = page.get_size()
                        if not all(math.isfinite(v) and v > 0 for v in (width, height)): raise ValueError('Некорректный размер страницы PDF')
                        bitmap = page.render(scale=min(1280 / width, 960 / height, 2))
                        try:
                            image = bitmap.to_pil(); output = BytesIO(); image.save(output, 'PNG')
                            result['previews'].append(thumbnail(output.getvalue(), 'image/png', index + 1))
                        finally: bitmap.close()
            result['text'] = '\n\n'.join(parts)
            if count > 8: result['warnings'].append(f'Превью: 8 представительных страниц из {count}; анализируется выбранная страница, не весь PDF')
            if not result['text'].strip(): result['warnings'].append('Нет текстового слоя. OCR исходного документа в этой версии не выполняется')
    elif extension in ('.docx', '.pptx'):
        with zipfile.ZipFile(BytesIO(data)) as archive:
            infos = archive.infolist()
            if len(infos) > 1024 or sum(i.file_size for i in infos) > 32 * 1024 * 1024: raise ValueError('Архив документа превышает лимит распаковки')
            for item in infos:
                name = item.filename
                if '\\' in name or ':' in name or PurePosixPath(name).is_absolute() or '..' in PurePosixPath(name).parts or item.flag_bits & 1:
                    raise ValueError('Небезопасный или зашифрованный архив документа')
                if item.file_size > 8 * 1024 * 1024 or item.file_size > max(1, item.compress_size) * 200:
                    raise ValueError('Превышен лимит размера или сжатия части документа')
                if 'vbaproject' in name.lower(): raise ValueError('Документы с макросами не поддерживаются')
            names = archive.namelist()
            if '[Content_Types].xml' not in names: raise ValueError('Не найден manifest Office-документа')
            if extension == '.docx':
                if 'word/document.xml' not in names: raise ValueError('Это не DOCX')
                root = xml(archive.read('word/document.xml'))
                paragraphs = [''.join(n.text or '' for n in p.iter() if n.tag.endswith('}t')) for p in root.iter() if p.tag.endswith('}p')]
                result['text'] = '\n'.join(paragraphs)
            else:
                slides = sorted((n for n in names if re.fullmatch(r'ppt/slides/slide\d+\.xml', n)), key=lambda n: int(re.search(r'(\d+)\.xml$', n)[1]))
                if not slides or len(slides) > 200: raise ValueError('PPTX должен содержать от 1 до 200 слайдов')
                parts = []; size = 0
                for index, name in enumerate(slides):
                    root = xml(archive.read(name)); text = '\n'.join(n.text or '' for n in root.iter() if n.tag.endswith('}t'))
                    part = f'Слайд {index + 1}.\n{text}'; size += len(part)
                    if size > MAX_TEXT: raise ValueError('Извлечённый текст превышает 200 000 символов')
                    parts.append(part)
                result['text'] = '\n\n'.join(parts); result['pages'] = len(slides)
                if role=='reference':
                    from app.pptx_references import preview_pptx
                    previews,metadata=preview_pptx(archive,slides)
                    result['previews']=[thumbnail(image,'image/png',number) for number,image in previews]
                    result['metadata']=metadata
                    result['warnings'].append('PPTX: приближённое превью текста, простых фигур и растровых изображений. Мастер-объекты, группы, диаграммы и эффекты могут отличаться; для точного вида загрузите PDF')
            result['warnings'].append('Извлечён доступный текст; изображения, формулы, заметки и сложная структура Office не конвертируются в слайды')
    else: raise ValueError('Поддерживаются TXT, MD, PDF, DOCX, PPTX, PNG, JPEG и WebP')
    if len(result['text']) > MAX_TEXT: raise ValueError('Извлечённый текст превышает 200 000 символов; файл не был обрезан')
    return result


def main():
    # Parsing needs no network. PDF rendering never initializes form/JS actions.
    def denied(*args, **kwargs): raise OSError('Network disabled in document parser')
    original_connect=socket.socket.connect
    def control_connect(sock,address):
        # Windows asyncio implements its wakeup socketpair on loopback. Browser
        # document requests remain denied by CSP and the Playwright route guard.
        if isinstance(address,tuple) and address[0] in ('127.0.0.1','::1'):return original_connect(sock,address)
        return denied()
    socket.socket.connect = control_connect; socket.create_connection = denied
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CPU, (25, 25))
    except ImportError: pass
    try:
        request = json.loads(sys.stdin.buffer.read(15 * 1024 * 1024))
        data = base64.b64decode(request['data'], validate=True)
        if not data or len(data) > 10 * 1024 * 1024: raise ValueError('Размер файла должен быть от 1 байта до 10 МиБ')
        result = extract(data, request['extension'],request.get('role','source'))
        print(json.dumps({'ok': True, 'result': result}, ensure_ascii=True))
    except Exception as error:
        print(json.dumps({'ok': False, 'error': str(error)[:400]}, ensure_ascii=True))


if __name__ == '__main__': main()
