import {ZetaHelperThread} from './assets/vendor/zetajs/zetaHelper.js';
const thread=new ZetaHelperThread(),{zetajs,css}=thread;
const prop=(Name,Value)=>new css.beans.PropertyValue({Name,Value});
let previous=null;
thread.thrPort.onmessage=e=>{
 const m=e.data;if(m.cmd!=='convert')return;
 try{
  if(previous){try{previous.close(true)}catch{} previous=null;}
  previous=thread.desktop.loadComponentFromURL('file://'+m.from,'_blank',0,[prop('Hidden',true)]);
  if(!previous)throw Error('Cannot open Word document');
  previous.storeToURL('file://'+m.to,[prop('Overwrite',true),prop('FilterName','writer_pdf_Export')]);
  zetajs.mainPort.postMessage({...m,cmd:'converted'});
 }catch(e){
  let reason=String(e?.message||e);
  try{const err=zetajs.catchUnoException(e);reason=err?.Message||reason}catch{}
  zetajs.mainPort.postMessage({...m,cmd:'failed',reason});
 }
};
thread.thrPort.postMessage({cmd:'ready'});