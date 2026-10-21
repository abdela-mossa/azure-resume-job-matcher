/* Poll only a real in-progress request; never invent progress or completion. */
(() => {
 const status=document.querySelector('[data-processing-state]');
 if(!status || !['waiting','queued','processing'].includes(status.dataset.processingState)) return;
 let delay=2000;
 async function poll(){
  try{
   const response=await fetch('/processing/status',{credentials:'same-origin',cache:'no-store'});
   const value=await response.json();
   if(response.ok && value.state!==status.dataset.processingState){window.location.reload();return;}
   if(response.status===410){window.location.reload();return;}
  }catch(error){ /* retain the last confirmed state; no success claim */ }
  delay=Math.min(delay*1.5,30000); setTimeout(poll,delay);
 }
 setTimeout(poll,delay);
})();
