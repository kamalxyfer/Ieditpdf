/* First-party WASM assembler. All assets come from the hosting origin. */
const PACKS = new Set(['soffice.wasm','soffice.data']);
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',event=>event.waitUntil(self.clients.claim()));
self.addEventListener('fetch',event=>{
  const u=new URL(event.request.url);
  if(u.origin!==self.location.origin || !PACKS.has(u.pathname.split('/').pop())) return;
  event.respondWith(servePackage(u.pathname.split('/').pop(), event.request));
});
async function servePackage(name,request){
  try {
    if(typeof DecompressionStream!=='function') throw Error('Browser has no streaming gzip decompressor');
    const base=new URL('./',self.registration.scope);
    const manifestResp=await fetch(new URL('wasm-assets/manifest.json',base),{cache:'no-cache'});
    if(!manifestResp.ok)throw Error('Asset manifest missing: '+manifestResp.status);
    const manifest=await manifestResp.json();
    const pack=manifest[name];
    if(!pack||!Number.isInteger(pack.parts)||pack.parts<1||pack.parts>40)throw Error('Invalid asset manifest for '+name);
    let index=0, reader=null;
    const pieces=new ReadableStream({
      async pull(controller){
        try{
          while(!reader){
            if(index>=pack.parts){controller.close();return;}
            const url=new URL('wasm-assets/'+name+'.gz.part'+String(index).padStart(3,'0'),base);
            url.searchParams.set('v',String(pack.sha256).slice(0,20));
            const resp=await fetch(url,{cache:'force-cache'});
            if(!resp.ok||!resp.body)throw Error('Missing asset '+url.pathname+' HTTP '+resp.status);
            reader=resp.body.getReader();index++;
          }
          const next=await reader.read();
          if(next.done){reader.releaseLock();reader=null;return;}
          controller.enqueue(next.value);
        }catch(e){controller.error(e)}
      }
    });
    const stream=pieces.pipeThrough(new DecompressionStream('gzip'));
    return new Response(stream,{status:200,headers:{
      'Content-Type':name.endsWith('.wasm')?'application/wasm':'application/octet-stream',
      'Cross-Origin-Resource-Policy':'same-origin',
      'X-iEditPDF-Asset-Origin':'self-hosted-split-gzip'
    }});
  }catch(err){
    return new Response('Cannot load self-hosted LibreOffice asset: '+err.message,{status:503,headers:{'Content-Type':'text/plain'}});
  }
}
