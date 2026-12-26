import { createServer } from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import { join, extname, normalize, resolve } from 'node:path';
const root=resolve(process.argv[2]||'./cloudflare-selfhost');
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.json':'application/json','.wasm':'application/wasm','.txt':'text/plain'};
createServer(async(req,res)=>{
 const pathname=decodeURIComponent(new URL(req.url,'http://localhost').pathname);
 const name=pathname==='/'?'/index.html':pathname;
 const file=resolve(root, name.startsWith('/')?name.slice(1):name);
 const headers={'Cross-Origin-Opener-Policy':'same-origin','Cross-Origin-Embedder-Policy':'require-corp','Cross-Origin-Resource-Policy':'same-origin','X-Content-Type-Options':'nosniff','Cache-Control':'public, max-age=120'};
 try{
 if(!file.startsWith(root+'/')&&file!==root)throw Error('Out of root');
 let bytes=await readFile(file);
 res.writeHead(200,{...headers,'Content-Type':mime[extname(file)]||'application/octet-stream'});
 res.end(bytes);
 }catch(err){res.writeHead(404,headers);res.end('Not found')}
}).listen(process.env.PORT||3000,'127.0.0.1',()=>console.log('QA self-host static server ready'));
