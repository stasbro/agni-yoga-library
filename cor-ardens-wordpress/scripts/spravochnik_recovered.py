"""Virtual heading recovery: preserve all stored text, previous IDs and anchors."""
from pathlib import Path
import json, re, html
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'wp-content/themes/cor-ardens/parts/spravochnik-glossary'
MAP=BASE/'navigation/recovered-headings.json'
def load_recovered():
    return json.loads(MAP.read_text()) if MAP.exists() else {}
def recover_html(body,page,records):
    rows=records.get(str(page),{})
    if not rows:return body
    def change(m):
        row=rows.get(m[1])
        if not row or html.unescape(m[2])!=row['line']:return m[0]
        parts=re.fullmatch(r'(.*?\s[–—])(?:\s+|$)(.*)',m[2],re.S)
        if not parts:raise ValueError((page,m[1],m[2]))
        head,rest=parts.groups()
        h=f'<h3 id="sprav-entry-{row["id"]}">{head}'
        if not rest:return f'<h3 id="sprav-entry-{row["id"]}"><span id="{m[1]}"></span>{head}</h3>'
        return h+f'</h3><p id="{m[1]}">{rest}</p>'
    return re.sub(r'<p id="([^"]+)">(.*?)</p>',change,body,flags=re.S)
