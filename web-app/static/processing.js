/* Poll only confirmed in-progress work, on either status or results pages. */
(() => {
 const status=document.querySelector('[data-processing-state]');
 if(!status || !['waiting','queued','processing','retrying'].includes(status.dataset.processingState)) return;
 const states=['waiting','queued','processing','retrying','completed','failed','timed-out','expired','regional-unavailable'];
 const notice=document.createElement('div');
 notice.className='notice'; notice.hidden=true;
 const message=document.createElement('p');
 message.setAttribute('role','status'); message.setAttribute('aria-live','polite');
 message.setAttribute('aria-atomic','true');
 const retry=document.createElement('button');
 retry.type='button'; retry.className='secondary'; retry.textContent='Retry status update';
 notice.append(message,retry); status.append(notice);
 let delay=2000, timer, busy=false, stopped=false;
 function reload(){stopped=true; window.location.reload();}
 async function poll(){
  if(busy || stopped) return;
  clearTimeout(timer); busy=true; retry.disabled=true;
  try{
   const response=await fetch('/processing/status',{credentials:'same-origin',cache:'no-store'});
   if(response.status===410){reload();return;}
   if(!response.ok) throw new Error('Status unavailable');
   const value=await response.json();
   if(!value || !states.includes(value.state)) throw new Error('Unconfirmed state');
   if(value.state==='completed'){
    stopped=true;
    if(status.dataset.resultsUrl) window.location.replace(status.dataset.resultsUrl);
    else window.location.reload();
    return;
   }
   if(value.state!==status.dataset.processingState){reload();return;}
   notice.hidden=true;
  }catch(error){
   message.textContent='Status updates are unavailable. The last confirmed status is shown; completion has not been confirmed. Try again shortly.';
   notice.hidden=false;
  }finally{
   busy=false; retry.disabled=false;
   if(!stopped){delay=Math.min(delay*1.5,30000); timer=setTimeout(poll,delay);}
  }
 }
 retry.addEventListener('click',poll);
 timer=setTimeout(poll,delay);
})();
