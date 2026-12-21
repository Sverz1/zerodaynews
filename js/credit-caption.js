// The complete publication name stays in the DOM. Only clipped names need a tooltip.
(() => {
  const selector='#list .credit .source > span:last-child:not(.pubmark,.mono)';
  const initial=new WeakMap(),seen=new WeakSet();
  const fit=new ResizeObserver(entries=>{
    for(const {target:name} of entries){
      const source=name.parentElement;
      if(!source || !name.isConnected){fit.unobserve(name);seen.delete(name);continue}
      if(!initial.has(source))initial.set(source,source.getAttribute('data-tip'));
      const original=initial.get(source);
      if(name.scrollWidth>name.clientWidth+1){
        source.dataset.tip=name.textContent.trim()+(original?' · '+original:'');
        if(!source.matches('a,button,[tabindex]')){
          source.tabIndex=0;
          source.dataset.publisherFocus='';
        }
      }else{
        if(original===null)delete source.dataset.tip;
        else source.dataset.tip=original;
        if(source.hasAttribute('data-publisher-focus')){
          source.removeAttribute('tabindex');
          delete source.dataset.publisherFocus;
        }
      }
    }
  });
  const reader=document.getElementById('reader');
  const observe=()=>reader.querySelectorAll(selector).forEach(name=>{
    if(!seen.has(name)){seen.add(name);fit.observe(name)}
  });
  observe();
  new MutationObserver(observe).observe(reader,{subtree:true,childList:true});
})();
