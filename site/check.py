"""Validate published HTML, local links, schema, sitemap, and download checksums."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
import hashlib,json,xml.etree.ElementTree as ET

root=Path(__file__).resolve().parent/'dist'
class Page(HTMLParser):
 def __init__(self):
  super().__init__(); self.h1=0;self.links=[];self.canonical=[];self.description=[];self.title='';self.in_title=False;self.in_schema=False;self.schemas=[];self.schema=''
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='h1':self.h1+=1
  if tag=='title':self.in_title=True
  if tag in ('a','img','link'):
   value=a.get('href',a.get('src',''))
   if value.startswith('/'):self.links.append(value)
  if tag=='link' and a.get('rel')=='canonical':self.canonical.append(a.get('href'))
  if tag=='meta' and a.get('name')=='description':self.description.append(a.get('content'))
  if tag=='script' and a.get('type')=='application/ld+json':self.in_schema=True;self.schema=''
 def handle_endtag(self,tag):
  if tag=='title':self.in_title=False
  if tag=='script' and self.in_schema:self.schemas.append(json.loads(self.schema));self.in_schema=False
 def handle_data(self,data):
  if self.in_title:self.title+=data
  if self.in_schema:self.schema+=data

titles=set();count=0
for file in root.rglob('*.html'):
 p=Page();p.feed(file.read_text())
 assert p.h1==1,(file,'One H1 required')
 assert p.title and p.title not in titles,(file,'Duplicate/missing title')
 titles.add(p.title)
 assert len(p.description)==1 and 60<=len(p.description[0])<=180,(file,'Description')
 assert len(p.canonical)==1 and p.canonical[0].startswith('https://'),(file,'Canonical')
 assert p.schemas,(file,'Structured data')
 assert not any('aggregateRating' in json.dumps(s) for s in p.schemas),'No invented ratings'
 for href in p.links:
  path=urlsplit(href).path
  target=root/path.lstrip('/')
  if path.endswith('/'):target=target/'index.html'
  assert target.is_file(),(file,'Missing local destination',href)
 count+=1
sitemap=ET.parse(root/'sitemap.xml')
assert len(sitemap.getroot())==count
assert 'Disallow: /' not in (root/'robots.txt').read_text()
for line in (root/'downloads'/'SHA256SUMS.txt').read_text().splitlines():
 digest,name=line.split('  ')
 assert hashlib.sha256((root/'downloads'/name).read_bytes()).hexdigest()==digest
print(f'Validated {count} pages, internal links, metadata, structured data, sitemap, robots, and download hashes.')
