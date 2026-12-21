// The credit is an icon in a story, with the publisher name in the shared tooltip.
(() => {
  function prepare(root){
    if(root.nodeType!==1)return;
    const selector='.credit .source';
    for(const source of root.matches(selector)?[root]:root.querySelectorAll(selector)){
      const name=source.querySelector('span:last-child:not(.pubmark,.mono)')?.textContent.trim();
      if(!name)continue;
      source.dataset.tip=name;
      if(source.matches('a')){
        const it=document.documentElement.lang==='it';
        const via=source.hostname==='news.google.com';
        const action=via?(it?'Apri tramite Google News':'Open via Google News'):(it?'Apri articolo':'Open article');
        if(via)source.dataset.tip=name+' · '+action;
        source.setAttribute('aria-label',name+' · '+action);
      }else{
        source.dataset.tip=name+' · '+(document.documentElement.lang==='it'?'Originale non disponibile':'Original unavailable');
        source.setAttribute('role','img');
        source.setAttribute('aria-label',source.dataset.tip);
        source.tabIndex=0;
      }
    }
  }
  const reader=document.getElementById('reader');
  prepare(reader);
  new MutationObserver(changes=>{
    for(const change of changes)for(const child of change.addedNodes)prepare(child);
  }).observe(reader,{childList:true,subtree:true});
})();
