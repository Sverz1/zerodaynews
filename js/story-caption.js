// Label the existing inline story disclosure. Click and keyboard handling stay native.
(() => {
  function prepare(root){
    if(root.nodeType!==1)return;
    const buttons=root.matches('button.group-link')?[root]:root.querySelectorAll('button.group-link');
    for(const button of buttons){
      if(button.querySelector('.story-open'))continue;
      const it=document.documentElement.lang==='it';
      const open=document.createElement('span'),close=document.createElement('span');
      open.className='story-open';
      close.className='story-close';
      open.textContent=it?'Espandi la vicenda':'Expand story';
      close.textContent=it?'Chiudi la vicenda':'Collapse story';
      button.replaceChildren(open,close);
    }
  }
  const reader=document.getElementById('reader');
  prepare(reader);
  new MutationObserver(list=>{
    for(const change of list)for(const child of change.addedNodes)prepare(child);
  }).observe(reader,{childList:true,subtree:true});
})();

