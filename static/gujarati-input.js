(() => {
  'use strict';
  const engine=window.erpGujaratiEngine;
  if(!engine)return;
  const language=()=>localStorage.getItem('erpLanguage')||'en';
  const mode=()=>localStorage.getItem('erpGujaratiInput')==='english'?'english':'phonetic';
  const allowedNames=new Set(['subject','description','item','reason','title','details','remarks','note','notes','location','unit','vendor','body']);
  const allowedIds=new Set(['hod-primary-field','hod-detail-field','hod-primary','hod-detail','hod-primary-value','hod-detail-value','detail-remarks','hod-subject','hod-description']);
  const eligible=el=>el&&typeof el.matches==='function'&&el.matches('textarea, input:not([type]), input[type="text"]')&&
    (allowedNames.has(el.name)||allowedIds.has(el.id))&&
    (el.closest('dialog')||el.closest('.create-dialog')||el.closest('.adv-form'));
  const states=new WeakMap(), snapshots=new WeakMap();
  let target=null;
  const controls=document.createElement('div');
  controls.className='gujarati-input-controls';
  controls.hidden=true;
  const select=document.createElement('select');
  select.setAttribute('aria-label','ગુજરાતી લખાણ પદ્ધતિ');
  [['phonetic','ગુજરાતી ટાઇપિંગ (English keyboard)'],['english','English → ગુજરાતી (સામાન્ય શબ્દો)']].forEach(([value,text])=>{
    const option=document.createElement('option');option.value=value;option.textContent=text;select.append(option);
  });
  const note=document.createElement('small');note.className='gujarati-input-note';
  controls.append(select,note);
  function sync(){
    select.value=mode();
    note.textContent=mode()==='english'?'ટાઇપ કરતાં જ સામાન્ય કોલેજ શબ્દસમૂહોનું ગુજરાતી રૂપાંતર થશે. શબ્દો સાચવતા પહેલાં તપાસો.':'English keyboard થી લખો — ગુજરાતી અક્ષરો તરત દેખાશે.';
  }
  function write(field,next){
    if(field.value!==next.display){
      field.value=next.display;
      if(document.activeElement===field&&typeof field.setSelectionRange==='function'){
        field.setSelectionRange(next.position,next.position);
      }
    }
    states.set(field,next);
  }
  select.addEventListener('change',()=>{
    localStorage.setItem('erpGujaratiInput',select.value);sync();
    if(target&&states.has(target)){
      const prior=states.get(target);
      if(target.value===prior.display){
        const display=engine.convert(prior.source,mode());
        write(target,{source:prior.source,display,position:display.length});
      }
    }
  });
  document.addEventListener('focusin',event=>{
    if(language()!=='gu'){controls.hidden=true;return;}
    if(controls.contains(event.target))return;
    if(!eligible(event.target)){controls.hidden=true;return;}
    target=event.target;target.insertAdjacentElement('afterend',controls);controls.hidden=false;sync();
  });
  // Capture input before downstream form listeners, making the actual form value
  // Gujarati immediately. Raw keystrokes remain local and are not saved.
  document.addEventListener('beforeinput',event=>{
    if(language()!=='gu'||!eligible(event.target)||event.isComposing)return;
    const field=event.target;
    snapshots.set(field,{value:field.value,start:field.selectionStart,end:field.selectionEnd});
  },true);
  document.addEventListener('input',event=>{
    const field=event.target;
    if(language()!=='gu'||!eligible(field)||event.isComposing)return;
    const prior=states.get(field);
    const before=snapshots.get(field);
    snapshots.delete(field);
    const fallback=prior&&field.value.startsWith(prior.display)?
      {value:prior.display,start:prior.display.length,end:prior.display.length}:null;
    const next=engine.resolveInput(prior,before||fallback,field.value,field.selectionStart??field.value.length,event.inputType||'insertText',mode());
    write(field,next);
  },true);
  document.addEventListener('compositionend',event=>{
    const field=event.target;
    if(language()!=='gu'||!eligible(field))return;
    // Native Gujarati IMEs already emit Gujarati, and are left unchanged.
    const display=engine.convert(field.value,mode());
    write(field,{source:field.value,display,position:display.length});
  },true);
  document.getElementById('save-settings')?.addEventListener('click',()=>{controls.hidden=true;});
  const style=document.createElement('style');
  style.textContent='.gujarati-input-controls{margin:7px 0 14px;display:flex;align-items:center;gap:5px;flex-wrap:wrap}.gujarati-input-controls[hidden]{display:none!important}.gujarati-input-controls select{font-size:12px;max-width:100%;margin:0}.gujarati-input-note{flex-basis:100%;color:var(--muted,#8496ab);font-size:11px;line-height:1.45}';
  document.head.append(style);
})();
