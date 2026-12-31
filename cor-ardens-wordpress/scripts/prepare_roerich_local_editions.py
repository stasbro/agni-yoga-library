#!/usr/bin/env python3
"""Prepare local text editions from the downloaded Roerich Library manifest; no network or WP writes."""
import argparse
import hashlib
import html
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET
from zipfile import ZipFile

SECTIONS = dict(zip(("Николай Рерих", "Юрий Рерих", "Святослав Рерих", "Современники Рерихов"),
                    ("nikolai", "yuri", "svetoslav", "contemporaries")))
DIARIES = {f"n-k-roerich-{i}": f"listy-dnevnika-nkr-{i}" for i in range(1, 4)}
SLUGS = {**DIARIES, "n-k-rerikh-2": "listy-dnevnika-nkr-2", "sample-levels": "dnevnik-manchzhurskoy-ekspeditsii"}
EXISTING = {"tsvety-morii", "tverdynya-plamennaya"}
SAFE = set("p h2 h3 h4 strong em br ul ol li blockquote table tbody tr td th sup sub u s pre hr".split())
ALIAS = {"b":"strong","i":"em","h1":"h2","h5":"h4","h6":"h4","strike":"s","del":"s","thead":"tbody","tfoot":"tbody"}
DROP = set("script style iframe object embed svg math canvas audio video source link img input button select textarea template nav head".split())
BLOCK = set("p h1 h2 h3 h4 h5 h6 ul ol blockquote table pre hr".split())
IGNORE_TOC = re.compile(r"^(?:содержание|оглавление|start|table of contents)[\W_]*$", re.I)
SAFE_SLUG = re.compile(r"[a-z0-9-]+\Z")
MIN_CHAP = 11000
PREF_CHAP = 18000
MAX_CHAP = 26000


def tag(e):
    return e.tag.rsplit("}", 1)[-1]

def norm(s):
    return " ".join(s.split())

def get_text(e):
    return norm("".join(e.itertext()))

def xml(z, name):
    info = z.getinfo(name)
    if info.file_size > 32_000_000:
        raise ValueError("oversized XML")
    data = z.read(info)
    if re.search(br"<!ENTITY\s", data, re.I):
        raise ValueError("entity declarations are not allowed")
    def replace_entity(m):
        name = m[1].decode("ascii")
        value = html.entities.html5.get(name+";")
        return b"".join(f"&#{ord(c)};".encode("ascii") for c in value) if value else b"&amp;"+m[1]+b";"
    data = re.sub(br"&([a-zA-Z][a-zA-Z0-9]+);", replace_entity, data)
    return ET.fromstring(data)

def resolve(base, href):
    u = urlsplit(href)
    if u.scheme or u.netloc or u.path.startswith("/"):
        raise ValueError("nonlocal archive path")
    path = posixpath.normpath(posixpath.join(posixpath.dirname(base), unquote(u.path))) if u.path else base
    if path == ".." or path.startswith("../") or "\\" in path:
        raise ValueError("invalid internal archive path")
    return path, unquote(u.fragment)

def esc(s):
    return html.escape(s or "", quote=False)

def styled(value, style):
    if re.search(r"font-style\s*:\s*italic", style, re.I):
        value = f"<em>{value}</em>"
    if re.search(r"font-weight\s*:\s*(?:bold|[6-9]00)\b", style, re.I):
        value = f"<strong>{value}</strong>"
    return value

def sanitize(e, styles):
    name = tag(e)
    if name in DROP:
        return ""
    content = esc(e.text) + "".join(sanitize(c, styles) + esc(c.tail) for c in e)
    dest = ALIAS.get(name, name)
    if name in {"span","font"}:
        style = e.get("style","") + ";" + ";".join(styles.get(k,"") for k in e.get("class","").split())
        if content.strip():
            content = styled(content, style)
    if dest not in SAFE:
        return content
    if dest in {"br","hr"}:
        return f"<{dest}/>"
    return f"<{dest}>{content}</{dest}>"

LAYOUT = {"div","section","article","main","center","body","header","footer","aside"}

def layout(e):
    return tag(e) in LAYOUT or (tag(e) in {"span","font"} and any(tag(c) in BLOCK for c in e.iter()))

def blocks(body):
    # Flatten layout wrappers, retaining paragraph-level content and local bookmark positions.
    if body.text and body.text.strip():
        yield None, body.text
    for e in body:
        n = tag(e)
        if n in DROP:
            pass
        elif layout(e):
            if e.attrib.get("id") or e.attrib.get("name"):
                yield e, None
            yield from blocks(e)
        else:
            yield e, None
        if e.tail and e.tail.strip():
            yield None, e.tail

def classify_toc(label):
    return label and not IGNORE_TOC.fullmatch(label)

def append_buffer(buf, title, ref, dest):
    if buf:
        body = "\n".join(b for b, _ in buf)
        count = sum(size for _, size in buf)
        if count > 0:
            dest.append({"title": title, "html": body, "source_ref": ref, "text_chars": count})
        buf.clear()

def to_chapters(items, default):
    result, buf = [], []
    ref, title, base, size, continuation = "", "", "", 0, 1
    pending = ""
    for path, marker, block, count in items:
        if marker and marker.casefold() not in {(pending or "").casefold(), (base or "").casefold()}:
            append_buffer(buf, title or default, ref, result)
            pending = marker
            size, continuation = 0, 1
        if not block:
            continue
        if size >= PREF_CHAP or (size >= MIN_CHAP and size + count > MAX_CHAP):
            append_buffer(buf, title, ref, result)
            continuation += 1
            title = f"{base} (продолжение {continuation})"
            size = 0
        if not buf:
            ref = path
            if pending or not title:
                base = pending or default
                title = base
                pending = ""
        buf.append((block, count))
        size += count
    append_buffer(buf, title or default, ref, result)
    for i, c in enumerate(result, 1):
        c["label"] = str(i)
    return result

def epub(z, default):
    container = xml(z, "META-INF/container.xml")
    opf = container.find(".//{*}rootfile").get("full-path")
    package = xml(z, opf)
    manifest = {e.get("id"): e for e in package.findall("./{*}manifest/{*}item")}
    spine = package.find("./{*}spine")
    chapters = []
    toc = {}
    styles = {}
    for item in manifest.values():
        if item.get("media-type") == "text/css":
            f, _ = resolve(opf, item.get("href"))
            css = z.read(f).decode("utf-8", "replace")
            for classes, values in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
                if re.search(r"font-(?:style|weight)", values, re.I):
                    for key in re.findall(r"\.([-\w]+)", classes):
                        styles[key] = styles.get(key, "")+";"+values
    ncx = manifest.get(spine.get("toc"))
    if ncx is not None:
        toc_file, _ = resolve(opf, ncx.get("href"))
        for nav in xml(z, toc_file).findall(".//{*}navPoint"):
            c, l = nav.find("./{*}content"), nav.find("./{*}navLabel")
            if c is not None and l is not None:
                toc.setdefault(resolve(toc_file, c.get("src")), get_text(l))
    else:
        for nav in manifest.values():
            if "nav" not in nav.get("properties", "").split():
                continue
            toc_file, _ = resolve(opf, nav.get("href"))
            for item in xml(z, toc_file).findall(".//{*}nav"):
                if not any(k.endswith("}type") and v == "toc" for k, v in item.attrib.items()):
                    continue
                for a in item.findall(".//{*}a"):
                    if a.get("href"):
                        toc.setdefault(resolve(toc_file, a.get("href")), get_text(a))
    seen, matched = set(), set()
    for itemref in spine:
        item = manifest.get(itemref.get("idref"))
        if item is None or item.get("media-type") not in {"application/xhtml+xml", "text/html"}:
            continue
        if "nav" in item.get("properties","").split():
            continue
        path, _ = resolve(opf, item.get("href"))
        if path in seen:
            continue
        seen.add(path)
        root = xml(z, path)
        body = root.find(".//{*}body")
        if body is None:
            continue
        bookmark = toc.get((path, ""))
        if (path,"") in toc:
            matched.add((path, ""))
        ignore = bookmark is not None and IGNORE_TOC.fullmatch(bookmark)
        if classify_toc(bookmark):
            chapters.append((path, bookmark, "", 0))
        for node, loose in blocks(body):
            if node is None:
                if not ignore:
                    chapters.append((path, "", f"<p>{esc(loose)}</p>", len(norm(loose))))
                continue
            own = tag(node)
            ids = [n.get("id") or n.get("name") for n in ([node] if layout(node) else node.iter())]
            keys = [(id_,toc[(path,id_)]) for id_ in ids if (path,id_) in toc]
            matched.update((path,k) for k,_ in keys)
            label = next((l for _,l in keys if classify_toc(l)), "")
            content = get_text(node)
            if keys and any(IGNORE_TOC.fullmatch(l) for _,l in keys):
                ignore = True
            elif len(content) < 80 and own in {"h1","h2","h3","h4","p"} and IGNORE_TOC.fullmatch(content):
                ignore = True
            if label:
                ignore = False
            if ignore and not label:
                # Some EPUBs ship a standalone printed TOC; others begin real content
                # in the same file with a native top-level heading.
                if own in {"h1","h2","h3"} and len(content) <= 160 and content and not any(tag(n) == "a" for n in node.iter()) and not IGNORE_TOC.fullmatch(content):
                    label, ignore = content, False
                else:
                    continue
            fragment = next((k for k,l in keys if l == label), "") if label else ""
            ref = f"{path}#{fragment}" if fragment else path
            if node.get("id") and not fragment:
                ref = f"{path}#{node.get('id')}"
            if layout(node):
                if label:
                    chapters.append((ref,label,"",0))
                continue
            if own in {"h1","h2"} and not label and 2 <= len(content) <= 150 and not any(existing[1] and norm(existing[1]).casefold() == content.casefold() for existing in chapters[-2:]):
                label = content
            if own == "table" and len(content) > MAX_CHAP:
                rows = [r for e in node for r in (list(e) if tag(e) in {"tbody","thead","tfoot"} else [e]) if tag(r) == "tr"]
                if rows:
                    batch, chars = [], 0
                    for row in rows:
                        row_len = len(get_text(row))
                        if chars + row_len > 4500 and batch:
                            chapters.append((ref,label,"<table><tbody>"+"".join(batch)+"</tbody></table>",chars))
                            label, batch, chars = "", [], 0
                        batch.append(sanitize(row,styles))
                        chars += row_len
                    if batch:
                        chapters.append((ref,label,"<table><tbody>"+"".join(batch)+"</tbody></table>",chars))
                    continue
            rendered = sanitize(node,styles)
            if not rendered.strip():
                continue
            if own not in BLOCK:
                if not content:
                    continue
                rendered = f"<p>{rendered}</p>"
            chapters.append((ref,label,rendered,len(content)))
    return to_chapters(chapters, default), {"spine_items": len(seen), "unresolved_toc_anchors": len(set(toc)-matched)}

def prop(e,name):
    el = e.find(f"./{{*}}{name}")
    if el is None:
        return None
    return next((v for k,v in el.attrib.items() if k.rsplit("}",1)[-1] == "val"), "")

def docx(z, default):
    root = xml(z,"word/document.xml")
    style_names={}
    if "word/styles.xml" in z.namelist():
        for st in xml(z,"word/styles.xml").findall("./{*}style"):
            sid = next((v for k,v in st.attrib.items() if k.endswith("}styleId")),None)
            if sid:
                style_names[sid]=prop(st,"name") or ""
    entries=[]
    body=root.find("./{*}body")
    for i,p in enumerate(body.findall(".//{*}p"),1):
        pp=p.find("./{*}pPr")
        style = prop(pp,"pStyle") if pp is not None else None
        style = style_names.get(style, style) or ""
        level = prop(pp,"outlineLvl") if pp is not None else None
        heading = re.match(r"(?i)(?:heading|заголовок)\s*(\d)",style)
        if re.fullmatch(r"(?i)TOC\s*\d+",style):
            continue
        bits=[]
        chunks=[]
        for r in p.findall(".//{*}r"):
            raw=[]
            for child in r:
                k=tag(child)
                if k=="t":
                    raw.append(esc(child.text))
                    chunks.append(child.text or "")
                elif k in {"br","cr"}:
                    raw.append("<br/>")
                    chunks.append("\n")
                elif k=="tab":
                    raw.append(" ")
                    chunks.append("\t")
            val="".join(raw)
            rp=r.find("./{*}rPr")
            if rp is not None and val:
                for k,to in (("i","em"),("b","strong"),("u","u"),("strike","s")):
                    v=prop(rp,k)
                    if v is not None and v not in {"false","0","off","none"}:
                        val=f"<{to}>{val}</{to}>"
                v=prop(rp,"vertAlign")
                if v in {"superscript","subscript"}:
                    to="sup" if v=="superscript" else "sub"
                    val=f"<{to}>{val}</{to}>"
            bits.append(val)
        s=norm("".join(chunks))
        if not s or IGNORE_TOC.fullmatch(s):
            continue
        label = s if heading or level is not None else ""
        dest = f"h{min(4,max(2,int(heading[1])+1))}" if heading else ("h2" if level is not None else "p")
        entries.append((f"word/document.xml#paragraph-{i}",label,f"<{dest}>{''.join(bits)}</{dest}>",len(s)))
    return to_chapters(entries,default), {"document_paragraphs":len(entries)}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=Path.home()/"Downloads"/"Cor Ardens — издания Рерихов")
    parser.add_argument("--output",type=Path,default=Path(__file__).resolve().parents[1]/"runtime/import/roerich-local-editions")
    args=parser.parse_args()
    source=args.source.resolve()
    args.output.mkdir(parents=True,exist_ok=True)
    rows=json.loads((source/"Источники.json").read_text(encoding="utf-8-sig"))
    results, skipped, slugs = [], [], set()
    for row in rows:
        url=row["source"]
        raw_slug=PurePosixPath(urlsplit(url).path).name
        slug=SLUGS.get(raw_slug,raw_slug)
        if not SAFE_SLUG.fullmatch(slug) or slug in slugs:
            raise ValueError(f"invalid or repeated slug: {slug}")
        slugs.add(slug)
        item={"slug":slug,"title":row["title"],"author":row["author"],"section":SECTIONS[row["section"]],"source_url":url}
        try:
            if slug in EXISTING:
                skipped.append({**item,"reason":"already-imported"})
                continue
            if row.get("status")!="downloaded" or not row.get("file"):
                skipped.append({**item,"reason":"no-local-file"})
                continue
            inp=(source/row["file"]).resolve()
            if source not in inp.parents:
                raise ValueError("source file outside the download directory")
            fmt=inp.suffix[1:].lower()
            if fmt not in {"epub","docx"}:
                raise ValueError("unsupported local format")
            with ZipFile(inp) as z:
                chapters, coverage=(epub if fmt=="epub" else docx)(z,item["title"])
            total=sum(c["text_chars"] for c in chapters)
            if total < 1000 or not chapters:
                raise ValueError("empty or implausibly short text")
            for c in chapters:
                sample=ET.fromstring("<page>"+c["html"].replace("\u000c","")+"</page>")
                if any(tag(e) not in SAFE or e.attrib for e in sample.iter() if e is not sample):
                    raise ValueError("unsafe HTML")
            details={"source_file":row["file"],"format":fmt,"sha256":hashlib.sha256(inp.read_bytes()).hexdigest(),"coverage":coverage}
            path=args.output/f"{slug}.json"
            path.write_text(json.dumps({"schema_version":1,**item,**details,"chapters":chapters},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            results.append({**item,**details,"file":path.name,"chapter_count":len(chapters),"text_chars":total})
        except (OSError, ValueError, ET.ParseError, KeyError, TypeError) as ex:
            skipped.append({**item,"reason":"invalid-local-file","detail":str(ex)})
    (args.output/"manifest.json").write_text(json.dumps({"schema_version":1,"books":results,"skipped":skipped},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"{len(results)} books; {sum(b['chapter_count'] for b in results)} reader pages; {len(skipped)} skipped")
    for b in skipped:
        if b["reason"]=="invalid-local-file":
            print(b["slug"],b["detail"])

if __name__ == "__main__":
    main()
