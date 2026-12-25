(()=>{
  const intro=document.getElementById('erp-intro');
  if(!intro)return;
  const main=document.querySelector('.login-shell');
  const reduced=window.matchMedia('(prefers-reduced-motion: reduce)');
  let seen=false;
  try{seen=sessionStorage.getItem('erpBlueIntroPlayed')==='1'}catch(e){}
  if(seen){intro.remove();return}
  if(main)main.inert=true;

  let started=false,completed=false,timer;
  const duration=1050;
  function finishImmediately(skipHadFocus){
    if(completed)return;
    completed=true;
    clearTimeout(timer);
    document.documentElement.classList.remove('login-handoff');
    main?.classList.remove('login-reveal');
    intro.remove();
    if(main)main.inert=false;
    if(skipHadFocus)document.getElementById('username')?.focus();
    document.removeEventListener('keydown',onKey);
  }
  function finish(){
    if(started)return;
    started=true;
    const skipHadFocus=intro.contains(document.activeElement);
    try{sessionStorage.setItem('erpBlueIntroPlayed','1')}catch(e){}
    const orbit=intro.querySelector('.intro-orbit');
    const source=orbit?.querySelector('img');
    const target=[...document.querySelectorAll('.brand-lockup img,.mobile-logo img')].find(el=>el.getBoundingClientRect().width>0);
    if(reduced.matches){finishImmediately(skipHadFocus);return}
    const from=source?.getBoundingClientRect(),to=target?.getBoundingClientRect();
    if(!orbit?.animate||!from?.width||!to?.width||Number(getComputedStyle(source).opacity)<.95){
      intro.classList.add('dismissed');
      timer=setTimeout(()=>finishImmediately(skipHadFocus),550);
      return;
    }
    const sourceTransform=getComputedStyle(source).transform;
    source.style.transform=sourceTransform;
    source.style.animation='none';
    const bounds=orbit.getBoundingClientRect();
    const scale=to.width/from.width;
    const dx=to.left+to.width/2-(from.left+from.width/2);
    const dy=to.top+to.height/2-(from.top+from.height/2);
    // Scale the orbit to the destination logo, matching both ring radii on arrival.
    const desktop=target.closest('.brand-lockup')!==null;
    const inner=desktop?18:6,outer=desktop?34:12;
    orbit.style.setProperty('--flight-inner-inset',((bounds.width-(to.width+2*inner)/scale)/2)+'px');
    orbit.style.setProperty('--flight-outer-inset',((bounds.width-(to.width+2*outer)/scale)/2)+'px');
    document.documentElement.classList.add('login-handoff');
    main?.classList.add('login-reveal');
    intro.classList.add('handoff');
    const flight=orbit.animate([
      {transform:'translate(0,0) scale(1)'},
      {transform:`translate(${dx}px,${dy}px) scale(${scale})`}
    ],{duration,easing:'cubic-bezier(.22,.75,.22,1)',fill:'forwards'});
    const complete=()=>finishImmediately(skipHadFocus);
    flight.finished.then(complete,complete);
    timer=setTimeout(complete,duration+100);
    window.addEventListener('resize',complete,{once:true});
  }
  function onKey(e){if(e.key==='Escape')finish()}
  intro.querySelector('button')?.addEventListener('click',finish);
  document.addEventListener('keydown',onKey);
  timer=setTimeout(finish,reduced.matches?300:2800);
})();
