#!/usr/bin/env bash
set -euo pipefail
SOURCE="${ZETA_ASSET_SOURCE:-https://cdn.zetaoffice.net/zetaoffice_latest}"
DEST="${1:-cloudflare-selfhost}"
mkdir -p "$DEST/wasm-assets"
TEMP="$(mktemp -d)"
trap 'rm -rf "$TEMP"' EXIT
for f in soffice.js soffice.data.js.metadata soffice.wasm soffice.data; do
  echo "Build-time fetch $f (NO run-time third-party CDN)"
  curl --fail --location --retry 4 --compressed --connect-timeout 30 --max-time 420 -o "$TEMP/$f" "$SOURCE/$f"
  test -s "$TEMP/$f"
  sha256sum "$TEMP/$f"
done
python3 - "$TEMP" "$DEST" <<'PY'
import gzip, hashlib, json, pathlib, sys
tmp=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2]); assets=out/'wasm-assets'
for item in ('soffice.js','soffice.data.js.metadata'):
    (out/item).write_bytes((tmp/item).read_bytes())
manifest={'format':'split-gzip-v1','source':'ZetaOffice LibreOffice WASM distribution downloaded at build-time; no runtime CDN'}
for name in ('soffice.wasm','soffice.data'):
    src=tmp/name
    if name=='soffice.wasm' and src.open('rb').read(4) != bytes([0,97,115,109]):
        raise RuntimeError('Invalid WebAssembly header. Abort publication.')
    source=src.read_bytes()
    gz= gzip.compress(source,compresslevel=6,mtime=0)
    part_size=20*1024*1024
    chunks=[gz[i:i+part_size] for i in range(0,len(gz),part_size)]
    for i,part in enumerate(chunks):
        (assets/f'{name}.gz.part{i:03}').write_bytes(part)
    manifest[name]={'parts':len(chunks),'raw_bytes':len(source),
       'compressed_bytes':len(gz),'sha256':hashlib.sha256(source).hexdigest(),
       'compressed_sha256':hashlib.sha256(gz).hexdigest()}
    print('SELF-HOST',name,len(source),'raw,',len(gz),'gzip,',len(chunks),'parts')
(assets/'manifest.json').write_text(json.dumps(manifest,indent=2))
print('SELF_HOST_MANIFEST',manifest)
PY
find "$DEST" -type f -size +24M -print -quit | grep -q . && { echo "ERROR: file exceeds Cloudflare Pages limit"; exit 1; } || true
