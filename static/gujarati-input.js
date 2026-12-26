(() => {
  'use strict';
  const language = () => localStorage.getItem('erpLanguage') || 'en';
  const mode = () => localStorage.getItem('erpGujaratiInput') === 'english' ? 'english' : 'phonetic';
  const allowedNames = new Set(['subject','description','item','reason','title','details','remarks','note','notes','location','unit','vendor','body']);
  const allowedIds = new Set(['hod-primary-field','hod-detail-field','hod-primary','hod-detail','hod-primary-value','hod-detail-value','detail-remarks','hod-subject','hod-description']);
  const eligible = el => el && (el.matches('textarea, input:not([type]), input[type="text"]')) &&
    (allowedNames.has(el.name)||allowedIds.has(el.id)) &&
    (el.closest('dialog') || el.closest('.create-dialog') || el.closest('.adv-form'));
  let target=null;
  const controls=document.createElement('div');
  controls.className='gujarati-input-controls';
  controls.hidden=true;
  const select=document.createElement('select');
  select.setAttribute('aria-label','ગુજરાતી લખાણ પદ્ધતિ');
  [['phonetic','ગુજરાતી ટાઇપિંગ (English keyboard)'],['english','English → ગુજરાતી (સામાન્ય શબ્દો)']].forEach(([value,text])=>{const option=document.createElement('option');option.value=value;option.textContent=text;select.append(option)});
  const preview=document.createElement('button');preview.type='button';preview.className='secondary small';preview.textContent='ગુજરાતીમાં ફેરવો';
  const note=document.createElement('small');note.className='gujarati-input-note';
  const status=document.createElement('small');status.setAttribute('role','status');status.className='gujarati-input-status';
  controls.append(select,preview,note,status);
  function sync(){
    select.value=mode();
    note.textContent=mode()==='english'?'સામાન્ય કોલેજ શબ્દસમૂહોનું ભાષાંતર; બાકીના શબ્દો ગુજરાતી લિપિમાં. સાચવતા પહેલાં તપાસો.':'English keyboard થી ગુજરાતી લખો. ફેરવીને તપાસો; સાચવતી વખતે પણ રૂપાંતર થશે.';
  }
  select.addEventListener('change',()=>{localStorage.setItem('erpGujaratiInput',select.value);sync();});
  preview.addEventListener('click',async()=>{
    const field=target;if(!field||!field.value.trim())return;
    const original=field.value;preview.disabled=true;status.textContent='રૂપાંતર થઈ રહ્યું છે…';
    try{
      const res=await erpFetch('/api/gujarati/convert',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:original,mode:mode()})});
      const result=await res.json();if(!res.ok)throw Error(result.error||'રૂપાંતર નિષ્ફળ');
      if(field.value===original){field.value=result.text;field.dispatchEvent(new Event('input',{bubbles:true}));status.textContent='ગુજરાતી લખાણ તપાસો અને જરૂર હોય તો સુધારો.';}
    }catch(err){status.textContent=err.message||'રૂપાંતર નિષ્ફળ';}
    finally{preview.disabled=false;}
  });
  document.addEventListener('focusin',event=>{
    if(language()!=='gu'){controls.hidden=true;return;}
    if(controls.contains(event.target))return;
    if(!eligible(event.target)){controls.hidden=true;return;}
    target=event.target;target.insertAdjacentElement('afterend',controls);controls.hidden=false;status.textContent='';sync();
  });
  document.getElementById('save-settings')?.addEventListener('click',()=>{controls.hidden=true;});
  const style=document.createElement('style');
  style.textContent='.gujarati-input-controls{margin:7px 0 14px;display:flex;align-items:center;gap:6px;flex-wrap:wrap}.gujarati-input-controls[hidden]{display:none!important}.gujarati-input-controls select{font-size:12px;flex:1;min-width:155px;max-width:100%;margin:0}.gujarati-input-controls button{font-size:12px;white-space:nowrap}.gujarati-input-note,.gujarati-input-status{flex-basis:100%;color:var(--muted,#8496ab);font-size:11px;line-height:1.45}.gujarati-input-status:empty{display:none}';
  document.head.append(style);
})();
