#!/usr/bin/env python3
"""Real browser ZetaJS LibreOffice WASM conversion tests. No mocks."""
import asyncio
import os
from pathlib import Path
from playwright.async_api import async_playwright
from pypdf import PdfReader
from docx import Document
from docx.shared import Inches

ROOT=Path.cwd()
OUTPUT=ROOT/"wasm-test-outputs"
OUTPUT.mkdir(exist_ok=True)

def make_fixtures():
    p=OUTPUT/"simple.docx"
    d=Document()
    d.add_heading("Word to PDF QA: Simple",0)
    d.add_paragraph("Bold, italic, and Unicode:").add_run(" Bold example").bold=True
    d.add_paragraph("Paragraph one, with text 12345 and punctuation.")
    d.add_paragraph("Bullet entry",style="List Bullet")
    d.save(p)
    q=OUTPUT/"tables-pages.docx"
    d=Document()
    d.add_heading("Table and page break",0)
    t=d.add_table(rows=1,cols=3)
    for c,s in zip(t.rows[0].cells,("Name","Value","Status")): c.text=s
    for n in range(10):
        c=t.add_row().cells
        c[0].text="Row %s"%n
        c[1].text=str(n*113)
        c[2].text="Verified"
    d.add_page_break()
    d.add_heading("Second page",0)
    d.add_paragraph("Second page content with table preceding it.")
    d.sections[0].header.paragraphs[0].text="iEditPDF QA header"
    d.sections[0].footer.paragraphs[0].text="iEditPDF QA footer"
    d.save(q)
    r=OUTPUT/"hindi-symbols.docx"
    d=Document()
    d.add_heading("Hindi and symbols",0)
    d.add_paragraph("नमस्ते दुनिया। यह वर्ड से पीडीएफ परीक्षण है।")
    d.add_paragraph("₹100, €50, π, ∑, α, β, Ω, ½, ².")
    d.save(r)
    return [p,q,r]

async def run():
    fixtures=make_fixtures()
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True,args=["--no-sandbox","--disable-dev-shm-usage"])
        page=await browser.new_page()
        page.on("console",lambda m: print("BROWSER",m.type,m.text[:1000]))
        page.on("pageerror",lambda e: print("PAGE ERROR",str(e)[:1000]))
        await page.add_init_script("""(() => {
            const original=URL.createObjectURL.bind(URL);
            URL.createObjectURL=(blob)=>{
              if(blob instanceof Blob && blob.type === 'application/pdf'){
                (window.__pdfBlobs ||= []).push(blob);
              }
              return original(blob);
            };
        })();""")
        url=os.getenv("TEST_URL","http://127.0.0.1:3000/")
        print("Opening",url,flush=True)
        await page.goto(url,wait_until="domcontentloaded",timeout=45000)
        isolated=await page.evaluate("crossOriginIsolated")
        print("Cross-origin isolation:",isolated,flush=True)
        assert isolated, "COOP/COEP headers absent; threaded WASM cannot run"
        await page.locator("#input:not([disabled])").wait_for(timeout=210000)
        print("WASM engine initialized and input enabled",flush=True)
        for f in fixtures:
            before=await page.evaluate("(window.__pdfBlobs||[]).length")
            await page.locator("#input").set_input_files(str(f))
            await page.wait_for_function("(n)=>(window.__pdfBlobs||[]).length>n",arg=before,timeout=210000)
            data=await page.evaluate("""async () => {
              const blob=window.__pdfBlobs.at(-1);
              return Array.from(new Uint8Array(await blob.arrayBuffer()));
            }""")
            pdf=OUTPUT/(f.stem+".pdf")
            pdf.write_bytes(bytes(data))
            assert pdf.read_bytes().startswith(b"%PDF-"),f"Invalid PDF: {f.name}"
            reader=PdfReader(str(pdf))
            assert len(reader.pages)>=1,"Empty PDF document"
            print("PASS",f.name,"->",pdf.name,"bytes",len(data),"pages",len(reader.pages),flush=True)
            await page.locator("#input:not([disabled])").wait_for(timeout=30000)
        await browser.close()
    print("ALL REAL BROWSER WASM CONVERSIONS PASS",flush=True)

if __name__=="__main__":
    asyncio.run(run())
