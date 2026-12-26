import asyncio,os,time,subprocess,json,shutil
from pathlib import Path
from playwright.async_api import async_playwright
from docx import Document
from docx.shared import Inches
from PIL import Image,ImageDraw
import fitz
OUT=Path('wasm-production-results').resolve();OUT.mkdir(exist_ok=True)
def fixtures():
 d=Document();d.add_heading('SIMPLE CONVERSION PASS',0);d.add_paragraph('Test phrase ALPHA-2026-DECEMBER')
 d.add_paragraph('Bold example').runs[0].bold=True;d.add_paragraph('Bullet entry',style='List Bullet');d.save(OUT/'simple.docx')
 d=Document();d.sections[0].header.paragraphs[0].text='EDITPDF QA HEADER';d.sections[0].footer.paragraphs[0].text='EDITPDF QA FOOTER'
 d.add_heading('COMPLEX TABLE IMAGE TEST',0);t=d.add_table(rows=1,cols=3);t.style='Table Grid'
 for c,s in zip(t.rows[0].cells,['Item','Price','Status']):c.text=s
 for i in range(12):
  c=t.add_row().cells;c[0].text=f'Row {i}';c[1].text=f'Rs {i*111}';c[2].text='Verified'
 im=Image.new('RGB',(640,250),'white');dr=ImageDraw.Draw(im);dr.rectangle((20,20,620,230),outline='#006e4a',width=10);dr.ellipse((80,80,190,190),fill='#0a9880')
 im.save(OUT/'test-image.png');d.add_picture(str(OUT/'test-image.png'),width=Inches(5))
 d.add_page_break();d.add_heading('SECOND PAGE MANUAL PAGE BREAK',0);d.add_paragraph('After forced page break.');d.save(OUT/'complex.docx')
 d=Document();d.add_heading('HINDI SYMBOLS',0);d.add_paragraph('नमस्ते दुनिया। यह वर्ड से पीडीएफ परीक्षण है।')
 d.add_paragraph('₹100 €50 π Ω α β ∑ EUR-GAMMA-DELTA-777');d.save(OUT/'hindi.docx')
 d=Document();d.add_heading('LONG DOCUMENT THROUGHPUT',0)
 for i in range(300):d.add_paragraph(f'Paragraph {i:03d}: '+('the quick brown fox jumps over the lazy dog. '*5))
 d.save(OUT/'long.docx')
 return ['simple','complex','hindi','long']
def inspect(name):
 path=OUT/f'{name}.pdf';data=path.read_bytes()
 assert data.startswith(b'%PDF-'),f'Not PDF: {name}'
 with fitz.open(path) as pdf:
  texts=[p.get_text() for p in pdf];pages=len(pdf);images=sum(len(p.get_images()) for p in pdf)
  assert pages>0
  if name=='simple': assert 'ALPHA-2026-DECEMBER' in ''.join(texts)
  if name=='complex': assert pages>=2 and images>=1 and 'SECOND PAGE' in ''.join(texts)
  if name=='hindi':assert 'EUR-GAMMA-DELTA-777' in ''.join(texts)
  if name=='long':assert pages>=5
  for i,p in enumerate(pdf):p.get_pixmap(matrix=fitz.Matrix(.5,.5),alpha=False).save(str(OUT/f'{name}-page{i+1}.png'))
  return {'file':name,'pages':pages,'bytes':len(data),'images':images,'chars':sum(map(len,texts))}
def parity(names):
 lo=shutil.which('libreoffice') or shutil.which('soffice')
 if not lo:print('DESKTOP_PARITY_SKIP: no LibreOffice executable');return
 ref=OUT/'desktop-reference';ref.mkdir(exist_ok=True)
 for n in names:
  x=subprocess.run([lo,'-env:UserInstallation=file:///tmp/wasm-qaref2026','--headless','--convert-to','pdf','--outdir',str(ref),str(OUT/f'{n}.docx')],capture_output=True,text=True,timeout=120)
  assert x.returncode==0 and (ref/f'{n}.pdf').exists(),f'Desktop reference error: {x.stderr}'
  with fitz.open(ref/f'{n}.pdf') as a,fitz.open(OUT/f'{n}.pdf') as b:
   print('PARITY',n,'desktop',len(a),'browser',len(b),flush=True)
   assert len(a)==len(b),f'Page count parity failed {n}'
   for i in range(len(a)):
    sa=' '.join(a[i].get_text().split());sb=' '.join(b[i].get_text().split())
    if sa and sb:
     ratio=min(len(sa),len(sb))/max(len(sa),len(sb))
     assert ratio>=.7,f'Lost text in {n}: page{i+1}, ratio{ratio:.2f}'
async def main():
 names=fixtures();events=[]
 async with async_playwright() as p:
  browser=await p.chromium.launch(headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
  page=await browser.new_page(accept_downloads=True)
  page.on('pageerror',lambda e:events.append(str(e)))
  page.on('console',lambda m:events.append('CONSOLE '+m.text[:700]) if m.type=='error' else None)
  external=[];page.on('request',lambda r:external.append(r.url) if r.url.startswith(('http:','https:')) and not r.url.startswith(os.environ.get('TEST_URL','http://127.0.0.1:3000/').rstrip('/')) else None)
  await page.goto(os.environ.get('TEST_URL','http://127.0.0.1:3000/'),wait_until='domcontentloaded',timeout=45000)
  assert await page.evaluate('crossOriginIsolated'),'Cross origin isolation disabled'
  await page.wait_for_function("document.querySelector('#status')?.textContent?.includes('Engine ready')",timeout=180000)
  if os.environ.get('REQUIRE_SELFHOST')=='1':
   assert await page.evaluate('!!navigator.serviceWorker.controller'),'Self-hosting service worker does not control page'
   print('PASS first-party browser service worker controls WASM',flush=True)
  print('PASS: standalone UI real browser WASM engine loaded',flush=True)
  async def convert(n):
   await page.locator('#file').set_input_files(str(OUT/f'{n}.docx'))
   await page.locator('#convert').click()
   start=time.monotonic()
   await page.wait_for_function("document.querySelector('#status')?.dataset?.state==='success'&&document.querySelector('#result')?.style?.display==='block'",timeout=180000)
   async with page.expect_download(timeout=45000) as wait:
    await page.locator('#download').click()
   dl=await wait.value;await dl.save_as(str(OUT/f'{n}.pdf'))
   x=inspect(n);x['seconds']=round(time.monotonic()-start,2);print('PASS',json.dumps(x,ensure_ascii=False),flush=True)
   return x
  report=[]
  for n in names:report.append(await convert(n))
  for i in range(5):await convert('simple')
  print('PASS repeated conversion 5/5',flush=True)
  bad=OUT/'unsupported.txt';bad.write_text('not DOCX')
  await page.locator('#file').set_input_files(str(bad));await page.locator('#convert').click()
  await page.wait_for_function("document.querySelector('#status')?.dataset?.state==='error'",timeout=15000)
  print('PASS unsupported extension rejected',flush=True)
  bad=OUT/'corrupt.docx';bad.write_bytes(b'not a zip document')
  await page.locator('#file').set_input_files(str(bad));await page.locator('#convert').click()
  await page.wait_for_function("document.querySelector('#status')?.dataset?.state==='error'",timeout=120000)
  print('PASS corrupted DOCX rejected',flush=True)
  mobile=await browser.new_context(**p.devices['Pixel 7'])
  mp=await mobile.new_page();await mp.goto(os.environ.get('TEST_URL','http://127.0.0.1:3000/'),wait_until='domcontentloaded',timeout=45000)
  assert await mp.locator('#file').is_visible(),'Mobile layout inaccessible'
  print('PASS Pixel 7 EMULATION layout, not physical Android',flush=True)
  await mobile.close();await browser.close()
  assert not external, f'Unexpected external third-party network requests: {external[:10]}'
  print('PASS: zero external network requests from browser',flush=True)
  print('BROWSER_ERRORS',events[-10:],flush=True)
 parity(names)
 (OUT/'report.json').write_text(json.dumps({'files':report,'console_errors':events},ensure_ascii=False,indent=2))
 print('ALL STANDALONE APP QA TESTS PASS',flush=True)
asyncio.run(main())