/* Authorization code + S256 PKCE. No implicit grant, secret or token persistence. */
"use strict";
(() => {
  const root=document.getElementById("viewer"); if(!root)return;
  const config=JSON.parse(root.dataset.config);
  const status=document.getElementById("viewer-status"),button=document.getElementById("viewer-signin"),content=document.getElementById("viewer-content");
  const storageKey="emerald-staff-pkce";
  const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
  let objectUrl=null;
  function clear(){if(objectUrl){URL.revokeObjectURL(objectUrl);objectUrl=null;}content.replaceChildren();content.hidden=true;}
  window.addEventListener("pagehide",clear);
  function fail(reference){clear();status.textContent="Attachment unavailable or access denied. No attachment was opened."+(uuid.test(reference||"")?" Reference: "+reference:"");button.disabled=true;}
  function base64(bytes){return btoa(String.fromCharCode(...bytes)).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"");}
  function random(){return base64(crypto.getRandomValues(new Uint8Array(48)));}
  async function boundedFetch(url,options){const abort=new AbortController(),timer=setTimeout(()=>abort.abort(),60000);try{return await fetch(url,{...options,signal:abort.signal,cache:"no-store",credentials:"omit",redirect:"error"});}finally{clearTimeout(timer);}}
  if(location.origin!==config.origin){fail();return;}
  button.addEventListener("click",async()=>{
    button.disabled=true;
    try{
      if(!uuid.test(config.requestId||""))throw Error();
      const verifier=random(),state=random(),challenge=base64(new Uint8Array(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(verifier))));
      sessionStorage.setItem(storageKey,JSON.stringify({verifier,state,id:config.requestId,created:Date.now()}));
      const url=new URL("https://login.microsoftonline.com/"+config.tenant+"/oauth2/v2.0/authorize");
      url.search=new URLSearchParams({client_id:config.clientId,response_type:"code",redirect_uri:config.redirectUri,response_mode:"fragment",scope:config.scope,state,code_challenge:challenge,code_challenge_method:"S256",prompt:"select_account"});
      location.assign(url.href);
    }catch(_){sessionStorage.removeItem(storageKey);fail();}
  });
  async function callback(){
    const parameters=new URLSearchParams(location.hash.slice(1));
    // Remove the single-use code/error before any dependency request or rendering.
    history.replaceState(null,"",location.pathname);
    button.hidden=true;status.textContent="Checking staff access…";
    try{
      const saved=JSON.parse(sessionStorage.getItem(storageKey)||"null");sessionStorage.removeItem(storageKey);
      if(!saved||parameters.has("error")||parameters.getAll("code").length!==1||parameters.getAll("state").length!==1||parameters.get("state")!==saved.state||!uuid.test(saved.id)||Date.now()-saved.created>300000||Date.now()<saved.created)throw Error();
      const response=await boundedFetch("https://login.microsoftonline.com/"+config.tenant+"/oauth2/v2.0/token",{method:"POST",headers:{"Content-Type":"application/x-www-form-urlencoded"},body:new URLSearchParams({client_id:config.clientId,grant_type:"authorization_code",code:parameters.get("code"),redirect_uri:config.redirectUri,code_verifier:saved.verifier,scope:config.scope})});
      if(!response.ok)throw Error();
      let token=await response.json();
      if(token.token_type!=="Bearer"||typeof token.access_token!=="string")throw Error();
      const file=await boundedFetch("/api/staff/attachments/"+saved.id,{headers:{Authorization:"Bearer "+token.access_token}});token=null;
      if(!file.ok){fail(file.headers.get("X-Emerald-Reference"));return;}
      const mime=(file.headers.get("Content-Type")||"").split(";")[0];
      if(!["image/png","image/jpeg","application/pdf"].includes(mime))throw Error();
      const blob=await file.blob();if(blob.size>5*1024*1024||!blob.size)throw Error();
      objectUrl=URL.createObjectURL(blob);
      const frame=document.createElement(mime==="application/pdf"?"iframe":"img");
      if(mime==="application/pdf"){frame.title="Scanned released attachment";frame.setAttribute("sandbox","allow-same-origin");}else frame.alt="Scanned released support attachment";
      frame.src=objectUrl;content.replaceChildren(frame);
      if(mime==="application/pdf"){
        const link=document.createElement("a");link.href=objectUrl;link.target="_blank";link.rel="noopener noreferrer";
        link.textContent="Open this authorized PDF in a new tab";content.appendChild(link);
      }
      content.hidden=false;status.textContent="Authorized released attachment.";
      history.replaceState(null,"","/staff/attachments/"+saved.id);
      setTimeout(()=>{clear();status.textContent="Viewer closed. Reopen the ticket link to sign in again.";},300000);
    }catch(_){fail();}
  }
  if(location.pathname==="/staff/attachment-callback")callback();
})();
