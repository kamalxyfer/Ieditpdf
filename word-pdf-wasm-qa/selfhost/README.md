# iEditPDF Word-to-PDF: self-hosted LibreOffice WASM (GitHub-only QA)

**Current status**: Isolated QA branch. No modifications to production website/main. No Cloudflare deployment. GitHub is the sole project/release location.

## Download from GitHub

**GitHub pre-release**: https://github.com/kamalxyfer/Ieditpdf/releases/tag/word-pdf-selfhost-qa-v1

Direct ZIP: https://github.com/kamalxyfer/Ieditpdf/releases/download/word-pdf-selfhost-qa-v1/iEditPDF-Word-to-PDF-SelfHosted-NoCDN-GitHub.zip

Complete downloadable binary package (~83 MB) includes:
- Actual LibreOffice WebAssembly engine (soffice.wasm and soffice.data packaged in 5 compressed chunks below 20 MiB each)
- Browser Word-to-PDF app (index.html)
- ZetaJS browser integration, worker code and first-party asset streaming service worker
- All supporting static files

This is a permanent GitHub Release asset, not a temporary GitHub Actions artifact.

## GitHub source and QA

- Source branch: word-pdf-lab-wasm-qa-20261226
- Code: word-pdf-wasm-qa/
- Self-hosted runner QA: .github/workflows/word-pdf-wasm-selfhost.yml
- Release creator: .github/workflows/word-pdf-publish-github-release.yml
- Last verified self-hosted and Wrangler QA: https://github.com/kamalxyfer/Ieditpdf/actions/runs/51980953921

The deployed browser app requires **zero third-party HTTP(S) requests**; source binaries were downloaded once during the build. Run-time LibreOffice conversion is performed entirely in the browser, not a conversion API.

The cloud browser tests passed:
- DOCX formatting, tables/embedded images, Hindi and long 26-page DOCX
- 5 repeated conversions and invalid/corrupted documents
- Desktop LibreOffice page-count parity with matching fonts
- Emulated Android Pixel 7 viewport
- Cross-origin isolated WASM and service-worker chunk decompression
- No third-party browser network requests
- Same results on local Wrangler static pages emulation

## Important GitHub Pages limitation

GitHub Pages *does not let you set COOP/COEP HTTP response headers directly*. This WASM build therefore **cannot just be switched to GitHub Pages without additional header/service-worker adaptation and testing**. GitHub Pages also has restrictions against commercial SaaS/business hosting. Do not use GitHub Pages to host a monetized production PDF converter without reviewing GitHub's policies.

**GitHub storage and GitHub hosting are different.** The requested source code, binary release and automated tests are all on GitHub; the tool has NOT been published as a live GitHub Pages website.

## Commercial production blockers

- Physical Android Chrome real-device test not done (Pixel 7 emulation passed).
- LibreOffice binary redistribution and third-party-license compliance require review.
- No guarantee of pixel-identical Microsoft Word formatting.
- Browser initial WASM download is around 80 MiB and RAM usage can be high.

This isolated QA build does not change https://www.ieditpdf.in or the main branch.
