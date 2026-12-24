"""EPUB 3 and OPDS 1.2 publication, intentionally independent of AI and RSS."""
from __future__ import annotations
import datetime as dt
import html
import json
import math
import re
import uuid
import zipfile
from io import BytesIO
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

TITLE = "The Morning Edit"
CSS = """body { margin: 0; padding: 0; font-family: serif; line-height: 1.5; color: #242024; }
h1 {font-size: 1.7em; line-height: 1.2; margin: .5em 0 .45em;}
h2 {font-size: 1.15em; margin: 1.4em 0 .4em;}
p {margin: 0 0 .9em; orphans: 2; widows: 2;}
.kicker {font-family: sans-serif; font-size: .75em; text-transform: uppercase; letter-spacing: .1em; color: #734653;}
.deck {font-style: italic; font-size: 1.05em;}
.meta {font-family: sans-serif; color: #624550; font-size: .82em;}
.rule {border-top: 2px solid #bc8291; margin: 1em 0;}
.source {border-top: 1px solid #9a858a; margin-top: 1.4em; padding-top: .75em; font-family: sans-serif; font-size: .82em;}
a {color: #704450; text-decoration: underline;}
nav ol {padding-left: 1.4em;} nav li {margin-bottom: .75em;}
.cover {margin:0; padding:0; text-align:center;} .cover img {width:100%; max-height:100%; object-fit:contain;}
.foot {font-size: .85em;} img {max-width:100%; height:auto;}
"""
XHTML = """<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="en" xml:lang="en">
<head><title>{title}</title><link rel="stylesheet" type="text/css" href="style.css"/></head><body>{body}</body></html>"""
def esc(s): return html.escape(str(s), quote=True)
def valid_url(u): return isinstance(u,str) and urlparse(u).scheme == "https" and bool(urlparse(u).hostname)
def wc(t): return len(re.findall(r"\b[\w’'-]+\b",t))
def words(a): return sum(wc(p) for p in a["paragraphs"])
def minutes(n): return max(1, round(n/200))
def cover(date: str, count: int, total: int, sample: bool=False) -> bytes:
    from PIL import Image, ImageDraw, ImageFont
    im=Image.new("RGB",(900,1350),"#f6e4e8"); d=ImageDraw.Draw(im)
    def font(size, serif=False, italic=False):
        names=["/usr/share/fonts/truetype/dejavu/DejaVuSerif"+("-Italic" if italic else "")+".ttf"] if serif else ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
        for name in names:
            try: return ImageFont.truetype(name,size)
            except OSError: pass
        return ImageFont.load_default(size=size)
    ink="#573840"; rose="#a56e79"
    for o in (39,53): d.rectangle((o,o,900-o,1350-o),outline=rose,width=2)
    d.text((450,150),"A  D A I L Y  R E A D I N G  J O U R N A L",font=font(21),fill=ink,anchor="mm")
    d.line((230,204,670,204),fill=rose,width=2)
    d.ellipse((420,250,480,310),outline=rose,width=2)
    d.line((450,237,450,323),fill=rose,width=2); d.line((407,280,493,280),fill=rose,width=2)
    d.text((450,435),"The Morning",font=font(83,True,True),fill=ink,anchor="mm")
    d.text((450,570),"EDIT",font=font(155,True),fill=ink,anchor="mm")
    d.line((135,676,765,676),fill=rose,width=3)
    d.text((450,732),dt.date.fromisoformat(date).strftime("%d %B %Y").upper(),font=font(32),fill=ink,anchor="mm")
    d.text((450,800),("SAMPLE EDITION" if sample else "THE DAILY EDITION"),font=font(24),fill=ink,anchor="mm")
    # Original line-art book, optimized for muted e-ink colours.
    d.arc((275,870,450,1040),200,350,fill=rose,width=4); d.arc((450,870,625,1040),190,340,fill=rose,width=4)
    d.line((450,965,450,1070),fill=rose,width=4)
    d.line((270,930,270,1050,450,1080,630,1050,630,930),fill=rose,width=4)
    d.text((450,1160),f"{count} stories   /   {minutes(total)} min read",font=font(31),fill=ink,anchor="mm")
    d.text((450,1230),"Curiosity without the scroll.",font=font(28,True,True),fill=ink,anchor="mm")
    out=BytesIO(); im.save(out,"JPEG",quality=88,optimize=True); return out.getvalue()

def xhtml(title, body): return XHTML.format(title=esc(title),body=body)
def build_epub(date: str, articles: list[dict], path: Path, sample=False) -> dict:
    dt.date.fromisoformat(date)
    assert articles and all(a.get("paragraphs") for a in articles)
    total=sum(words(a) for a in articles)
    title=f"{TITLE} · {date}" + (" (Sample)" if sample else "")
    ident=str(uuid.uuid5(uuid.NAMESPACE_URL, "morning-edit/"+date+("/sample" if sample else "")))
    stamp=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    cover_bytes=cover(date,len(articles),total,sample)
    listing="".join(f'<li><a href="article{i}.xhtml">{esc(a["title"])}</a><br/><span class="meta">{esc(a["category"])} · {esc(a["kind"])} · {minutes(words(a))} min</span></li>' for i,a in enumerate(articles,1))
    contents=xhtml("Contents",f'<p class="kicker">{esc(date)} · {"Sample issue" if sample else "Daily issue"}</p><h1>{TITLE}</h1><p class="deck">A little space for curiosity.</p><div class="rule"></div><p class="meta">{len(articles)} stories · {total:,} words · approximately {minutes(total)} minutes at 200 words per minute</p><nav epub:type="toc" id="toc"><h2>Contents</h2><ol>{listing}</ol></nav><p class="foot">Original AI-assisted explainers and briefings; full text only when verified as public domain or permissively licensed. Source links lead to original material. Any archival pieces are labeled. Not medical or investment advice.</p>')
    manifest=['<item id="css" href="style.css" media-type="text/css"/>','<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>','<item id="cover-img" href="cover.jpg" media-type="image/jpeg" properties="cover-image"/>','<item id="cover" href="cover.xhtml" media-type="application/xhtml+xml"/>','<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>']
    spine=['<itemref idref="cover"/>','<itemref idref="nav"/>']
    docs={}
    ncxpoints=[]
    for i,a in enumerate(articles,1):
        manifest.append(f'<item id="a{i}" href="article{i}.xhtml" media-type="application/xhtml+xml"/>')
        spine.append(f'<itemref idref="a{i}"/>')
        ncxpoints.append(f'<navPoint id="p{i}" playOrder="{i}"><navLabel><text>{esc(a["title"])}</text></navLabel><content src="article{i}.xhtml"/></navPoint>')
        paragraphs=[]
        for p in a["paragraphs"]:
            if p.startswith("## "): paragraphs.append(f'<h2>{esc(p[3:])}</h2>')
            else: paragraphs.append(f'<p>{esc(p)}</p>')
        citations=[]
        for src in a.get("sources",[]):
            if valid_url(src.get("url")): citations.append(f'<li><a href="{esc(src["url"])}">{esc(src.get("name","Original source"))}</a>{(" · "+esc(src["date"])) if src.get("date") else ""}</li>')
        sourcebox=f'<div class="source"><strong>Sources &amp; further reading</strong><ul>{"".join(citations)}</ul></div>' if citations else ""
        body=f'<p class="kicker">{esc(a["category"])} · {esc(a["kind"])}</p><h1>{esc(a["title"])}</h1><p class="meta">{minutes(words(a))} min read</p><p class="deck">{esc(a.get("deck",""))}</p><div class="rule"></div>{"".join(paragraphs)}{sourcebox}<p class="meta"><a href="nav.xhtml">Back to contents</a></p>'
        docs[f"EPUB/article{i}.xhtml"]=xhtml(a["title"],body)
    opf=f'''<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="en">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="bookid">urn:uuid:{ident}</dc:identifier><dc:title>{esc(title)}</dc:title><dc:language>en</dc:language><dc:creator>Morning Edit</dc:creator><dc:date>{date}</dc:date><meta property="dcterms:modified">{stamp}</meta><meta name="cover" content="cover-img"/></metadata>
<manifest>{"".join(manifest)}</manifest><spine toc="ncx">{"".join(spine)}</spine></package>'''
    ncx=f'''<?xml version="1.0" encoding="utf-8"?><ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head><meta name="dtb:uid" content="urn:uuid:{ident}"/><meta name="dtb:depth" content="1"/><meta name="dtb:totalPageCount" content="0"/><meta name="dtb:maxPageNumber" content="0"/></head><docTitle><text>{esc(title)}</text></docTitle><navMap>{"".join(ncxpoints)}</navMap></ncx>'''
    path.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(path,"w") as z:
        z.writestr("mimetype","application/epub+zip",compress_type=zipfile.ZIP_STORED)
        data={"META-INF/container.xml":'<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="EPUB/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>',
              "EPUB/content.opf":opf,"EPUB/toc.ncx":ncx,"EPUB/style.css":CSS,"EPUB/nav.xhtml":contents,"EPUB/cover.jpg":cover_bytes,
              "EPUB/cover.xhtml":xhtml("Cover",'<div class="cover"><img src="cover.jpg" alt="The Morning Edit cover"/></div>'),**docs}
        for name,blob in data.items(): z.writestr(name,blob,compress_type=zipfile.ZIP_DEFLATED)
    validate_epub(path)
    return {"date":date,"title":title,"id":ident,"file":path.name,"words":total,"minutes":minutes(total),"stories":len(articles),"stamp":stamp,"cover":cover_bytes}

def validate_epub(path):
    with zipfile.ZipFile(path) as z:
        assert z.namelist()[0]=="mimetype" and z.getinfo("mimetype").compress_type==zipfile.ZIP_STORED
        assert z.read("mimetype")==b"application/epub+zip" and z.testzip() is None
        for n in z.namelist():
            if n.endswith((".xml",".opf",".ncx",".xhtml")): ET.fromstring(z.read(n))
        ns={"o":"http://www.idpf.org/2007/opf"}
        opf=ET.fromstring(z.read("EPUB/content.opf"))
        items={i.attrib["id"]:i.attrib["href"] for i in opf.findall("o:manifest/o:item",ns)}
        assert all("EPUB/"+f in z.namelist() for f in items.values())
        assert all(i.attrib["idref"] in items for i in opf.findall("o:spine/o:itemref",ns))

def publish_catalog(folder: Path, book: dict, keep=30):
    folder.mkdir(parents=True,exist_ok=True)
    coverfile=book["file"].replace(".epub",".jpg")
    (folder/coverfile).write_bytes(book["cover"])
    record={k:v for k,v in book.items() if k!="cover"} | {"cover":coverfile}
    index=folder/"issues.json"
    old=json.loads(index.read_text()) if index.exists() else []
    allbooks=sorted([record]+[x for x in old if x["id"]!=record["id"] and x["date"]!=record["date"]], key=lambda x:x["date"],reverse=True)
    records=allbooks[:keep]
    for x in old:
        if x["file"] not in {y["file"] for y in records}:
            for fname in (x["file"],x["cover"]):
                if Path(fname).name==fname: (folder/fname).unlink(missing_ok=True)
    index.write_text(json.dumps(records,indent=2))
    entries=[]
    for x in records:
        entries.append(f'''<entry><title>{esc(x["title"])}</title><id>urn:uuid:{esc(x["id"])}</id><updated>{esc(x["stamp"])}</updated><author><name>Morning Edit</name></author><summary>{x["stories"]} stories · {x["minutes"]} min reading</summary><link rel="http://opds-spec.org/acquisition/open-access" href="{esc(x["file"])}" type="application/epub+zip"/><link rel="http://opds-spec.org/image" href="{esc(x["cover"])}" type="image/jpeg"/><link rel="http://opds-spec.org/image/thumbnail" href="{esc(x["cover"])}" type="image/jpeg"/></entry>''')
    feed=f'''<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"><id>urn:uuid:7cadd59d-7405-42c6-85ac-f4261bf2964d</id><title>{TITLE}</title><updated>{esc(records[0]["stamp"])}</updated><author><name>Morning Edit</name></author><link rel="self" href="catalog.xml" type="application/atom+xml;profile=opds-catalog;kind=acquisition"/><link rel="http://opds-spec.org/sort/new" href="catalog.xml" type="application/atom+xml;profile=opds-catalog;kind=acquisition"/>{"".join(entries)}</feed>'''
    ET.fromstring(feed); (folder/"catalog.xml").write_text(feed)
    links="".join(f'<li><a href="{esc(x["file"])}">{esc(x["title"])}</a> · {x["minutes"]} min</li>' for x in records)
    (folder/"index.html").write_text(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{TITLE}</title><style>body{{max-width:650px;margin:45px auto;padding:0 20px;background:#f9edef;color:#422d35;font:18px/1.6 Georgia,serif}}a{{color:#784250}}li{{margin:.8em 0}}</style></head><body><h1>{TITLE}</h1><p>Daily reading journal. To add in KOReader, use the URL of <a href="catalog.xml">this OPDS catalog</a>.</p><ul>{links}</ul></body></html>''')
    (folder/".nojekyll").touch()
