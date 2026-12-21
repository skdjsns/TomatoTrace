from pathlib import Path
import zipfile,re,xml.etree.ElementTree as ET,io
p=Path(__file__).resolve().parents[1]/'docs/slides/db/bio3514-database-slides.pptx';stream=io.BytesIO()
with zipfile.ZipFile(p) as src,zipfile.ZipFile(stream,'w',compression=zipfile.ZIP_DEFLATED) as dst:
 for n in src.namelist():
  raw=src.read(n)
  if n=='[Content_Types].xml':
   ns='http://schemas.openxmlformats.org/package/2006/content-types';ET.register_namespace('',ns);root=ET.fromstring(raw)
   for ch in list(root):
    name=ch.attrib.get('PartName','').lstrip('/')
    if name and name not in src.namelist():
     assert re.fullmatch('ppt/slideMasters/slideMaster[0-9]+.xml',name),name
     root.remove(ch)
   raw=ET.tostring(root,encoding='utf-8',xml_declaration=True)
  if n=='ppt/charts/chart1.xml' and b'multiLvlStrRef' in raw:
   assert raw.count(b'<c:lvl>') == raw.count(b'<c:multiLvlStrRef>')
   raw=raw.replace(b'multiLvlStrRef',b'strRef').replace(b'multiLvlStrCache',b'strCache').replace(b'<c:lvl>',b'').replace(b'</c:lvl>',b'')
  dst.writestr(n,raw)
p.write_bytes(stream.getvalue());print('Removed only dangling master declarations.')
