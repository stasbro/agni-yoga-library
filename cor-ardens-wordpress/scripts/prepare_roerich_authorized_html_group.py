#!/usr/bin/env python3
"""Import the six authorized public HTML editions into local intermediate JSON (no WP writes)."""
import concurrent.futures
from hashlib import sha256
from html.parser import HTMLParser
import json
import re
from urllib.parse import urljoin, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request
from xml.etree import ElementTree as ET
import prepare_roerich_local_editions as common

ROOT=common.Path(__file__).resolve().parents[1]
DOMAIN="https://roerich-lib.ru"
SLUGS={
 "zhizn-ramakrishny","zhizn-vivekanandy","vselenskoe-evangelie-vivekanandy",
 "spirina-psikhich-energiya","s-n-rerikh-budite-v-sebe-prekrasnoe-1","s-n-rerikh-budite-v-sebe-prekrasnoe-2"}
OMIT={"5709","5708","5707","5706","6762","6771","6790","6780","6782"}
# The volumes' online contents order, retaining the edition's English summaries.
ORDER={
 "s-n-rerikh-budite-v-sebe-prekrasnoe-1":["6760","6770","6769","6768","6767","6766","6764","6765","6763","6761"],
 "s-n-rerikh-budite-v-sebe-prekrasnoe-2":["6789","6788","6787","6786","6785","6784","6783","6781","6779","6778"],
}
SPIRINA={"pred":"Предисловие к первому изданию","vved":"Введение","nakopl":"Накопление",
         "rastoch":"Расточение","polz":"Практическое применение психической энергии","lit":"Литература"}
VOID=set("area base br col embed hr img input link meta param source track wbr".split())
HOSTS={"roerich-lib.ru","www.roerich-lib.ru"}


class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        u=urlsplit(newurl)
        if u.scheme!="https" or u.hostname not in HOSTS:
            raise ValueError("off-site redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)


class Tree(HTMLParser):
    def __init__(self, body):
        super().__init__(convert_charrefs=True)
        self.tree=ET.Element("document")
        self.stack=[self.tree]
        self.feed(body)
        self.close()

    def handle_starttag(self,k,attrs):
        # HTML permits optional end tags in legacy book content.
        if self.stack[-1].tag=="p" and k in common.BLOCK|{"div","section","center"}:
            self.stack.pop()
        if self.stack[-1].tag==k and k in {"li","td","th","tr","option","p"}:
            self.stack.pop()
        e=ET.SubElement(self.stack[-1],k,{a:b or "" for a,b in attrs})
        if k not in VOID:
            self.stack.append(e)

    def handle_startendtag(self,k,attrs):
        self.handle_starttag(k,attrs)
        if k not in VOID:
            self.handle_endtag(k)

    def handle_endtag(self,k):
        for i in range(len(self.stack)-1,0,-1):
            if self.stack[i].tag==k:
                del self.stack[i:]
                break

    def handle_data(self,data):
        e=self.stack[-1]
        if len(e):e[-1].tail=(e[-1].tail or "")+data
        else:e.text=(e.text or "")+data


def fetch(path):
    if not path.startswith("/") or path.startswith("//"):
        raise ValueError("invalid source path")
    req=Request(DOMAIN+path,headers={"User-Agent":"Cor Ardens text edition preparation"})
    with build_opener(SafeRedirect()).open(req,timeout=20) as r:
        raw=r.read(6_000_001)
        if len(raw)>6_000_000 or r.headers.get_content_type()!="text/html":
            raise ValueError("not a bounded HTML article")
    tree=Tree(raw.decode("utf-8-sig")).tree
    main=next((n for n in tree.iter("main") if n.get("id")=="tm-main"),None)
    if main is None:
        raise ValueError(f"no main article: {path}")
    return main,sha256(raw).hexdigest()


def links(main,path):
    out={}
    for a in main.iter("a"):
        rel=urlsplit(urljoin(DOMAIN+path,a.get("href","")))
        if rel.hostname not in HOSTS or not re.match(re.escape(path)+r"/\d{3,}-[^/]+$",rel.path):
            continue
        title=common.get_text(a)
        if title:
            out.setdefault(rel.path,title)
    return out


def article(main,path):
    for parent in main.iter():
        for i, n in enumerate(parent):
            if n.tag=="div" and n.get("class")=="uk-panel uk-margin" and i:
                prev=parent[i-1]
                if prev.tag=="div" and common.get_text(prev).startswith("Просмотры:"):
                    return n
    raise ValueError(f"article body not found: {path}")


def edition_info(main):
    info=next((e for e in main.iter() if e.get("class","").split() == ["category-desc"]),None)
    if info is None:
        info=next((e for e in main.iter() if "category-desc" in e.get("class","").split()),None)
    return info


def article_items(node,path,title,*,spirina=False,split=False):
    result=[]
    head=title
    section_title=None
    active_spirina=None
    for e,loose in common.blocks(node):
        if e is None:
            if loose.strip():
                result.append((DOMAIN+path,head,f"<p>{common.esc(loose)}</p>",len(common.norm(loose))))
                head=""
            continue
        text=common.get_text(e)
        own=e.tag
        if not text and own not in {"hr","br"} and len(e)==0:
            continue
        if "uk-pagination" in e.get("class","") or text.startswith("Скачать книгу в формате:"):
            continue
        if e.get("id") and e.get("id").startswith("sigplus"):
            continue
        ids=[c.get("id") or c.get("name") for c in ([e] if common.layout(e) else e.iter())]
        raw_anchor=next((i for i in ids if i and (i in SPIRINA if spirina else not i.startswith(("_ftn","_edn")))),None)
        if spirina and raw_anchor:
            if raw_anchor!="polz":
                section_title=SPIRINA[raw_anchor]
            else:
                # For this heading use the running title in the source TOC.
                section_title=title_links.get(raw_anchor,SPIRINA[raw_anchor])
            active_spirina=raw_anchor
        ref=DOMAIN+path
        if raw_anchor:
            ref+="#"+raw_anchor
        elif spirina and active_spirina:
            ref+="#"+active_spirina
        if common.layout(e):
            continue
        if spirina and not active_spirina:
            if any((c.get("href") or "").startswith("/spirina-psikhich-energiya-nakoplenie#") for c in e.iter("a")):
                continue
        if split and own=="h2" and text and len(text)<=180 and not head:
            bare=ET.fromstring(ET.tostring(e))
            # Print-note numbers remain in the body but not in the contents label.
            for ch in list(bare):
                if ch.tag=="sup":bare.remove(ch)
            label=common.get_text(bare)
            if label and not common.IGNORE_TOC.fullmatch(label):
                section_title=label
        rendered=common.sanitize(e,{})
        if not rendered.strip():
            continue
        if own not in common.BLOCK:
            if not text:
                continue
            rendered=f"<p>{rendered}</p>"
        result.append((ref,section_title or head,rendered,len(text)))
        head,section_title="",None
    return result


def nid(path):
    return urlsplit(path).path.rstrip("/").rsplit("/",1)[-1].split("-",1)[0]


def build(row):
    section,author,title,path=row
    slug=path.rsplit("/",1)[-1]
    main,digest=fetch(path)
    fingerprints=[digest]
    items=[]
    omitted=[]
    if slug=="spirina-psikhich-energiya":
        global title_links
        body=article(main,path)
        title_links={(a.get("href") or "").split("#",1)[1]:common.get_text(a)
          for a in body.iter("a") if (a.get("href") or "").startswith("/spirina-psikhich-energiya-nakoplenie#")}
        items=article_items(body,path,"Об издании",spirina=True)
        wanted=set(SPIRINA)
        present={ref.rsplit("#",1)[-1] for ref,label,_,n in items if "#" in ref and n>0}
        if wanted-present:
            raise ValueError(f"missing inline sections: {sorted(wanted-present)}")
        source_sections=len(wanted)
    else:
        toc=links(main,path)
        sources={}
        if slug=="vselenskoe-evangelie-vivekanandy":
            if len(toc)!=2:
                raise ValueError("expected both Gospel parts")
            for part, part_title in toc.items():
                pag,dig=fetch(part)
                fingerprints.append(dig)
                for link, label in links(pag,part).items():
                    sources[link]=part_title+" · "+label
        else:
            sources=toc
        omitted=[{"source_ref":DOMAIN+p,"title":t} for p,t in sources.items() if nid(p) in OMIT]
        sources={p:t for p,t in sources.items() if nid(p) not in OMIT}
        if slug in ORDER:
            expected=ORDER[slug]
            if set(expected)!={nid(p) for p in sources}:
                raise ValueError(f"unexpected anthology TOC: {slug}")
            sources=dict(sorted(sources.items(),key=lambda it:expected.index(nid(it[0]))))
        desired={"zhizn-ramakrishny":17,"zhizn-vivekanandy":11,"vselenskoe-evangelie-vivekanandy":9}
        if not sources or (slug in desired and len(sources)!=desired[slug]):
            raise ValueError(f"chapter count discrepancy: {slug} ({len(sources)})")
        info=edition_info(main)
        if info is not None:
            items+=article_items(info,path,"Об издании")
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            for (p,label),(pag,dig) in zip(sources.items(),pool.map(fetch,sources)):
                fingerprints.append(dig)
                section_items=article_items(article(pag,p),p,label,split=slug in ORDER)
                if sum(n for _,_,_,n in section_items)<100:
                    if nid(p) not in {"6761"}:
                        raise ValueError(f"missing or too short body: {p}")
                items+=section_items
        source_sections=len(sources)
    chapters=common.to_chapters(items,title)
    assert len(chapters)>3
    for i,c in enumerate(chapters,1):
        sample=ET.fromstring("<page>"+c["html"]+"</page>")
        assert c["label"]==str(i) and c["text_chars"]>0 and c["source_ref"].startswith(DOMAIN+"/"+path.split("/")[1]+"/"), c["source_ref"]
        assert not any(e.attrib or e.tag not in common.SAFE for e in sample.iter() if e is not sample)
    return {"schema_version":1,"slug":slug,"section":section,"author":author,"title":title,
      "source_url":DOMAIN+path,"source_file":DOMAIN+path,"format":"html","sha256":sha256("".join(fingerprints).encode()).hexdigest(),
      "coverage":{"source_sections":source_sections,"omitted":omitted},"chapters":chapters}


def main():
    out=ROOT/"runtime/import/roerich-local-editions"
    out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for line in (ROOT/"wp-content/themes/cor-ardens/roerich-sources.tsv").read_text().splitlines():
        parts=line.split("|")
        if len(parts)>=4 and parts[3].rsplit("/",1)[-1] in SLUGS:
            rows.append(parts[:4])
    assert len(rows)==len(SLUGS)
    for row in rows:
        slug=row[3].rsplit("/",1)[-1]
        dest=out/(slug+".json")
        if dest.exists():
            print("SKIP existing",slug,flush=True)
            continue
        try:
            book=build(row)
            with dest.open("x",encoding="utf-8") as f:
                f.write(json.dumps(book,ensure_ascii=False,indent=2)+"\n")
            c=book["chapters"]
            print(slug,len(c),sum(x["text_chars"] for x in c),book["coverage"]["source_sections"],flush=True)
        except (OSError,ValueError,AssertionError,ET.ParseError) as e:
            print("ERROR",slug,repr(e),flush=True)

if __name__=="__main__":
    main()
