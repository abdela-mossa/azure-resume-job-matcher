// Controlled DOM unit checks: these do not prove a real browser layout.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
let checks=0;const check=x=>{assert.ok(x);checks++};
function setup(demo,available){
 const elements={};
 for(const id of ['contact-form','contact-message','contact-message-count','contact-attachment','contact-submit','contact-feedback','contact-subject'])elements[id]={value:'',files:[],dataset:{},listeners:{},attrs:{},disabled:false,hidden:true,textContent:'',addEventListener(n,f){this.listeners[n]=f},setCustomValidity(s){this.validationMessage=s},focus(){this.focused=true},setAttribute(k,v){this.attrs[k]=v},removeAttribute(k){delete this.attrs[k]}};
 const f=elements['contact-form'];f.dataset={demo:String(demo),available:String(available)};
 f.reportValidity=()=>Object.values(elements).every(e=>!e.validationMessage);
 const window={listeners:{},addEventListener(n,f){this.listeners[n]=f}};
 vm.runInNewContext(fs.readFileSync('static/contact.js','utf8'),{document:{getElementById:id=>elements[id]},window});
 const submit=()=>{let prevented=false;f.listeners.submit({preventDefault(){prevented=true}});return prevented};
 const e=elements; e['contact-message'].value='Synthetic';e['contact-subject'].value='Synthetic';f.listeners.input();
 return {e,f,submit,window};
}
for(const [demo,available] of [[true,false],[false,true],[false,false]]){
 const {e,f,submit,window}=setup(demo,available),file=e['contact-attachment'],button=e['contact-submit'];
 check(button.disabled===(!demo&&!available));
 for(const files of [[{name:'empty.pdf',size:0}],[{name:'bad.exe',size:12}],[{name:'big.png',size:5242881}],[{name:'a.pdf',size:10},{name:'b.pdf',size:10}]]){
  file.files=files;file.listeners.change();check(!!file.validationMessage);check(submit());
 }
 file.files=[{name:'valid.PDF',size:5242880}];file.listeners.change();check(!file.validationMessage);
 e['contact-message'].value=' ';f.listeners.input();check(submit());e['contact-message'].value='Synthetic';f.listeners.input();
 if(demo){check(submit());check(e['contact-feedback'].textContent.includes('not sent or saved'));check(!button.disabled)}
 else if(available){check(!submit());check(button.disabled);check(f.attrs['aria-busy']==='true');check(submit());window.listeners.pageshow();check(!button.disabled);check(!('aria-busy'in f.attrs))}
 else check(submit());
}
console.log(JSON.stringify({checks,pass:true,scope:'controlled DOM unit checks; browser acceptance pending'}));
