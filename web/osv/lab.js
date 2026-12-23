'use strict';
// The archived renderer chooses its example from this attribute at startup.
const kind=location.hash.slice(1);
if(['cpu','bank','memory'].includes(kind)){
 document.querySelector('main').dataset.lab=kind;
}else{
 document.querySelector('main').textContent='This sample lab is unavailable.';
}
if(location.search==='?inline'){
 document.documentElement.classList.add('inline');
 new ResizeObserver(([entry])=>{
  const height=Math.ceil(entry.target.getBoundingClientRect().height);
  window.parent.postMessage({type:'osv:height',height},location.origin);
 }).observe(document.querySelector('main'));
}
// Run the lab's local calculation without enabling form navigation in the sandbox.
document.addEventListener('click',event=>{
 const submitter=event.target.closest('button[type=submit]');
 if(!submitter?.form)return;
 event.preventDefault();
 const form=submitter.form;
 if(form.reportValidity())form.dispatchEvent(new SubmitEvent('submit',{submitter,cancelable:true,bubbles:true}));
});
document.addEventListener('keydown',event=>{
 if(event.key==='Escape'&&window.parent!==window){
  window.parent.postMessage('osv:close',location.origin);
 }
});
