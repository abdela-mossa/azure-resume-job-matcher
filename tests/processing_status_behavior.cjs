/* Existing browser script behavior in a small DOM/fetch harness; no browser claim. */
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const source=fs.readFileSync(path.join(__dirname,'../static/processing.js'),'utf8');
function harness(state,resultsUrl){
 class Element{
  constructor(){this.children=[];this.attrs={};this.events={};this.hidden=false;}
  append(...nodes){this.children.push(...nodes);}
  setAttribute(k,v){this.attrs[k]=v;}
  addEventListener(k,fn){this.events[k]=fn;}
 }
 const status=new Element();status.dataset={processingState:state};if(resultsUrl)status.dataset.resultsUrl=resultsUrl;
 const timers=new Map(),replies=[],calls=[],replacements=[];let number=0,reloads=0;
 const ctx={document:{querySelector:()=>state===null?null:status,createElement:()=>new Element()},
  window:{location:{reload:()=>reloads++,replace:url=>replacements.push(url)}},
  setTimeout:(fn,delay)=>{timers.set(++number,{fn,delay});return number;},
  clearTimeout:id=>timers.delete(id),
  fetch:async(url,options)=>{calls.push({url,options});const reply=replies.shift();if(reply instanceof Error)throw reply;return reply;}
 };
 vm.runInNewContext(source,ctx);
 return {status,timers,replies,calls,replacements,get reloads(){return reloads;},
  async tick(){const [id,t]=timers.entries().next().value;timers.delete(id);await t.fn();},
  response(state,status=200){return {status,ok:status===200,json:async()=>({state})};}};
}
(async()=>{
 let h=harness(null);assert.equal(h.timers.size,0);
 h=harness('completed');assert.equal(h.timers.size,0);
 h=harness('queued');h.replies.push(h.response('queued'));await h.tick();
 assert.equal(h.calls[0].url,'/processing/status');assert.equal(h.calls[0].options.credentials,'same-origin');
 assert.equal(h.calls[0].options.cache,'no-store');assert.equal(h.reloads,0);assert.equal(h.status.children[0].hidden,true);
 assert.equal([...h.timers.values()][0].delay,3000);
 h.replies.push(h.response('unavailable',503));await h.tick();
 const notice=h.status.children[0],message=notice.children[0],retry=notice.children[1];
 assert.equal(notice.hidden,false);assert.match(message.textContent,/last confirmed status/);
 assert.equal(message.attrs['aria-live'],'polite');assert.equal(retry.type,'button');assert.equal(retry.disabled,false);
 assert.equal(h.status.dataset.processingState,'queued');assert.equal(h.reloads,0);
 h.replies.push(h.response('completed'));await retry.events.click();
 assert.equal(h.reloads,1);assert.equal(h.timers.size,0);
 h=harness('processing');h.replies.push({status:410,ok:false,json:async()=>{throw Error('must not read expired body');}});
 await h.tick();assert.equal(h.reloads,1);assert.equal(h.timers.size,0);
 h=harness('waiting');h.replies.push(h.response('invented-success'));await h.tick();
 assert.equal(h.reloads,0);assert.equal(h.status.children[0].hidden,false);
 h=harness('processing');h.replies.push(new Error('private SDK details'));await h.tick();
 assert.doesNotMatch(h.status.children[0].children[0].textContent,/private SDK/);assert.equal(h.reloads,0);
 h=harness('processing');h.replies.push(h.response('completed'));await h.tick();assert.equal(h.reloads,1);
 h=harness('queued','/results');h.replies.push(h.response('completed'));await h.tick();
 assert.deepEqual(h.replacements,['/results']);assert.equal(h.reloads,0);assert.equal(h.timers.size,0);
 assert(h.calls.every(c=>!c.options.method||c.options.method==='GET'));
 console.log('PASS: no-request/terminal guards, confirmed polling, unavailable+retry, expiry, invalid payload, network failure, automatic saved results without POST or looping');
})().catch(error=>{console.error(error);process.exitCode=1;});
