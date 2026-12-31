"""Local DOCX/JSON conversion queue outside the public WordPress directory."""
from pathlib import Path, PurePosixPath
import fcntl
import hashlib
import importlib.util
import json
import re
import sys
import time
import zipfile

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT.parent
JOBS=ROOT/'runtime/import/jobs'


def check_docx(path):
    with zipfile.ZipFile(path) as archive:
        entries=archive.infolist()
        if len(entries)>5000 or sum(e.file_size for e in entries)>80*1024*1024:
            raise ValueError('Документ слишком большой после распаковки (до 80 МБ).')
        for entry in entries:
            name=PurePosixPath(entry.filename)
            if name.is_absolute() or '..' in name.parts or '\\' in entry.filename:
                raise ValueError('Небезопасный путь внутри DOCX.')
            if entry.file_size>20*1024*1024 or entry.file_size>max(1024*1024,entry.compress_size*200):
                raise ValueError('Слишком сильное сжатие или слишком большое вложение DOCX.')
            if entry.filename.endswith('.xml'):
                data=archive.read(entry)
                if re.search(br'<!\s*(?:DOCTYPE|ENTITY)',data,re.I):
                    raise ValueError('XML с внешними сущностями не поддерживается.')
        if 'word/document.xml' not in archive.namelist():raise ValueError('Это не документ DOCX.')


def validate_bundle(bundle):
    book=bundle.get('book',{});pages=bundle.get('pages',[])
    if not isinstance(book,dict) or not book.get('key') or not book.get('title') or not 1<=len(pages)<=1000:
        raise ValueError('Нужны карточка книги и от 1 до 1000 страниц.')
    seen=set()
    size=0
    for page in pages:
        if not isinstance(page,dict) or not isinstance(page.get('html'),str) or not page.get('key') or page['key'] in seen:
            raise ValueError('Страницы должны иметь текст и уникальные ключи.')
        if not isinstance(page.get('notes',[]),list):raise ValueError('Неверный список примечаний.')
        size+=len(page['html'])
        for note in page.get('notes',[]):
            if not isinstance(note,dict) or not isinstance(note.get('id'),str):raise ValueError('Неверное примечание.')
            size+=len(note.get('html',note.get('text','')))
        seen.add(page['key'])
    if size>20*1024*1024:raise ValueError('Текст слишком большой: разбейте импорт на книги до 20 МБ текста.')
    return bundle


def docx_bundle(path,request,job):
    check_docx(path)
    sys.path.insert(0,str(SOURCE))
    import import_notebook_collection as converter
    from notebook_editorial import notebook_display
    spec=importlib.util.spec_from_file_location('pilot_prepare',ROOT/'scripts/prepare_pilot.py')
    prepare=importlib.util.module_from_spec(spec);spec.loader.exec_module(prepare)
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    key='docx-'+digest[:20]
    converter.DIST=job
    converter.PAGE=re.compile(r'^(Разворот|Страница|Страницы|Лист)\s+(\d+(?:[./]\d+)?[а-яa-z]*(?:\s*[-–—]\s*\d+(?:[./]\d+)?[а-яa-z]*)?)(?=[.\s(]|$)',re.I)
    importer=converter.Importer(path,key)
    try:
        rows=importer.read();pages=[]
        for index,row in enumerate(rows):
            display=notebook_display(row,index=index)
            markup=re.sub(r'<img\b[^>]*>',prepare.canonical_image,display['html'])
            markup,blocks=prepare.add_block_ids(markup,key+':'+row['pageSlug'])
            pages.append({'key':key+':'+row['pageSlug'],'title':row['displayTitle'],'html':markup,
                'notes':display['notes'],'order':index,'label':row['navLabel'],'path':'','source_hash':digest})
        warnings=list(importer.warnings)
        if len(rows)==1:warnings.append('Границы исходных страниц не найдены: документ представлен одной страницей. Проверьте структуру.')
        warnings.append('Автоматический импорт не заменяет редакторскую сверку с оригиналом.')
        return {'version':1,'book':{'key':key,'slug':'book-'+digest[:12],
            'title':request.get('title') or 'Новая книга','description':'','section':request.get('section','urusvati'),
            'archive':{'date':request.get('date',''),'records':len(pages),'sourceSHA256':digest}},
            'pages':pages,'warnings':warnings,
            'images':[str(p.relative_to(job)) for p in (job/'assets').rglob('*') if p.is_file()]}
    finally:importer.z.close()


def process(job):
    request=json.loads((job/'request.json').read_text())
    if request['format']=='docx':bundle=docx_bundle(job/'source.docx',request,job)
    elif request['format']=='json':
        bundle=json.loads((job/'source.json').read_text());bundle=validate_bundle(bundle)
        if request.get('title'):bundle['book']['title']=request['title']
        bundle['book']['section']=request.get('section','urusvati')
        if request.get('date'):bundle['book'].setdefault('archive',{})['date']=request['date']
        # JSON bundles cannot instruct the worker to read other host files.
        bundle['images']=[]
    else:raise ValueError('Поддерживаются только DOCX и подготовленный JSON.')
    return validate_bundle(bundle)


def main():
    JOBS.mkdir(parents=True,exist_ok=True)
    lock=(JOBS/'.worker.lock').open('w')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:return
    print('Локальный конвертер DOCX готов',flush=True)
    while True:
        (JOBS/'.heartbeat').write_text(str(time.time()))
        for request in JOBS.glob('*/request.json'):
            job=request.parent
            if (job/'result.json').exists():continue
            try:result={'ok':True,'bundle':process(job)}
            except Exception as error:result={'ok':False,'error':str(error)}
            temporary=job/'result.tmp'
            temporary.write_text(json.dumps(result,ensure_ascii=False))
            temporary.replace(job/'result.json')
        time.sleep(.5)


if __name__=='__main__':main()
