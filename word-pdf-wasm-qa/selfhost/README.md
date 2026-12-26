# iEditPDF Word-to-PDF: independent self-hosted LibreOffice WASM
Status: Automated testing on an isolated GitHub branch. Not merged to main, not deployed to the live iEditPDF website.

## How it works
- JavaScript interface: allotropia/ZetaJS (MIT).
- Conversion engine: LibreOffice WebAssembly executed inside browser through UNO writer_pdf_Export.
- At GitHub Actions build time ONLY, official engine files are fetched, checked and packaged. Deployed site does not use ZetaOffice CDN.
- Large soffice.wasm and soffice.data binaries are gzip compressed and split into pieces smaller than 20MiB; Cloudflare Pages permits up to 25 MiB per file.
- A first-party service worker streams and decompresses these pieces as the LibreOffice loader requests binaries.
- Word files are processed in the browser. No external document conversion API.

## Testing
Run: .github/workflows/word-pdf-wasm-selfhost.yml.
Real Chromium test verifies WASM startup, valid PDFs, Word tables and embedded image, Hindi, a long document, 5 repeated conversions, invalid/corrupt inputs, desktop LibreOffice page count parity, emulated Pixel 7 layout and ZERO browser third-party HTTP(S) requests.

## Deploy separate preview
1. In a successful GitHub Actions workflow run download artifact ieditpdf-WASM-selfhost-cloudflare-preview.
2. Create a NEW Cloudflare Pages project. Do not overwrite the live iEditPDF website.
3. Upload the unzipped artifact contents including _headers, wasm-join-sw.js, soffice.js, soffice.data.js.metadata, wasm-assets and assets.
4. Confirm crossOriginIsolated true, navigator.serviceWorker.controller active and no CDN requests.
5. Test on your actual Android Chrome before integrating into iEditPDF.

## Caveats
- LibreOffice is NOT Microsoft Word and cannot guarantee pixel-identical documents.
- First load can transfer tens of megabytes; runtime memory use for complex documents can exceed 500 MB.
- The Cloudflare Pages free tier still has quotas and there is no unlimited hosting SLA.
- Self-hosting removes the THIRD-PARTY ZetaOffice CDN, not Cloudflare's own edge delivery.
- ZetaJS MIT attribution is not all of the licensing obligations. The bundled LibreOffice/Qt/WASM binaries require redistribution and source-availability compliance under their applicable licenses. Verify before releasing publicly.
- Avoid uploading confidential Word files to any server. Current conversion is local in the browser.
