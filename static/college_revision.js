(() => {
 const $=id=>document.getElementById(id);
 const role=document.body.dataset.role;
 const make=(tag,text,cls)=>{const el=document.createElement(tag);if(text)el.textContent=text;if(cls)el.className=cls;return el};
 const button=(text,fn)=>{const b=make('button',text,'secondary small');b.type='button';b.addEventListener('click',fn);return b};
 const call=async(url,method='GET',data)=>{const res=await erpFetch(url,{method,...(data===undefined?{}:{headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})});const json=await res.json();if(!res.ok)throw Error(json.error||'Unable to complete request');return json};
 const notify=(text,error=false)=>{if(typeof toast==='function')toast(text,error);else alert(text)};
 let hasPin=false;
 if(role==='HOD'&&document.body.dataset.demoRole!=='true'){
  const settings=document.querySelector('#settings .settings-grid');
  const section=make('div','','panel');section.append(make('h2','HOD authorization PIN'),make('p','Use a separate six-digit PIN to confirm sending and receiving records.'));
  const form=make('form');const field=(name,label)=>{let l=make('label',label),i=make('input');i.type='password';i.name=name;i.autocomplete='off';i.required=name!=='old_pin';if(name!=='password'){i.inputMode='numeric';i.pattern='[0-9]{6}';i.maxLength=6}l.append(i);form.append(l);return l};
  field('password','Current account password');const old=field('old_pin','Current PIN (if configured)');field('pin','New PIN');const b=make('button','Save PIN','primary');b.type='submit';form.append(b);section.append(form);settings?.append(section);
  const refresh=async()=>{try{hasPin=(await call('/api/college/pin')).configured;old.hidden=!hasPin;old.querySelector('input').required=hasPin;document.querySelectorAll('.college-pin-field').forEach(x=>{x.hidden=!hasPin;x.querySelector('input').required=hasPin})}catch(e){notify(e.message,true)}};
  refresh();form.addEventListener('submit',async e=>{e.preventDefault();try{await call('/api/college/pin','POST',Object.fromEntries(new FormData(form)));form.reset();await refresh();notify('Authorization PIN saved.')}catch(e){notify(e.message,true)}});
 }
 const quick=$('quick-language');if(quick){quick.value=localStorage.getItem('erpLanguage')||'en';quick.addEventListener('change',()=>{const lang=$('language');if(lang){lang.value=quick.value;$('save-settings').click()}})}
 const reportUrl=(kind,id,layout='letterhead')=>'/reports/college?'+new URLSearchParams({dataset:kind,id,layout});
 function preview(kind,id,layout){window.open(reportUrl(kind,id,layout),'_blank','noopener')}
 window.collegeRecordTools=(parent,kind,record)=>{
  if(kind==='complaints'&&record.issue_type)parent.append(make('p','Issue type: '+record.issue_type,'muted'));
  if(kind==='inventory'){parent.append(make('p','Estimated total: ₹'+((record.estimated_unit_cost||0)*record.quantity/100).toLocaleString('en-IN',{minimumFractionDigits:2}),'muted'))}
  if(kind==='pio'&&record.attachment){const a=make('a','Supporting PDF','attachment-link');a.href='/attachments/'+encodeURIComponent(record.attachment);parent.append(a)}
  const row=make('div','','college-actions');const sel=make('select');[['letterhead','College letterhead'],['blank','Blank paper'],['stationery','Preprinted letterhead']].forEach(([v,t])=>{const o=make('option',t);o.value=v;sel.append(o)});
  const b=button('Preview / Print',()=>preview(kind,record.id,sel.value));row.append(sel,b);
  const logs=make('details');logs.append(make('summary','Activity log'));const list=make('div');logs.append(list);logs.addEventListener('toggle',async()=>{if(!logs.open)return;try{const out=await call('/api/college/logs/'+kind+'/'+encodeURIComponent(record.id));list.replaceChildren();if(!out.rows.length)list.append(make('p','No updates recorded.'));out.rows.forEach(r=>list.append(make('p',r.created_at+' · '+r.actor+' · '+r.action)))}catch(e){list.textContent=e.message}});
  parent.append(row);if(role!=='Visitor')parent.append(logs);
 };
 const forms=[['complaint-modal','complaints'],['inventory-modal','inventory'],['pio-modal','pio']];
 forms.forEach(([id,kind])=>{
  if(kind==='pio'?!['Dean','PIO'].includes(role):!['Dean','HOD'].includes(role))return;
  const modal=$(id),form=modal?.querySelector('form');if(!form)return;
  const row=make('div','','college-actions');const save=button('Save draft',async()=>{try{let fields={};new FormData(form).forEach((v,k)=>{if(typeof v==='string'&&k!=='pin')fields[k]=v});await call('/api/college/drafts/'+kind,'PUT',fields);notify('Draft saved. Supporting files must be reselected when submitting.')}catch(e){notify(e.message,true)}});
  const load=button('Load draft',async()=>{try{const {fields}=await call('/api/college/drafts/'+kind);if(!Object.keys(fields).length)return notify('No saved draft.');if(fields.department&&form.elements.department){form.elements.department.value=fields.department;form.elements.department.dispatchEvent(new Event('change'))}Object.entries(fields).forEach(([k,v])=>{const input=form.elements.namedItem(k);if(input)input.value=v});form.dispatchEvent(new Event('input'));notify('Draft loaded.')}catch(e){notify(e.message,true)}});
  const clear=button('Discard draft',async()=>{if(!confirm('Discard the saved draft?'))return;try{await call('/api/college/drafts/'+kind,'DELETE');notify('Draft discarded.')}catch(e){notify(e.message,true)}});row.append(save,load,clear);form.insertBefore(row,form.querySelector('[type="submit"]'));
  if(role==='HOD'&&kind!=='pio'){const l=make('label','Authorization PIN','college-pin-field');l.hidden=!hasPin;const i=make('input');i.name='pin';i.type='password';i.inputMode='numeric';i.maxLength=6;i.pattern='[0-9]{6}';i.required=hasPin;l.append(i);form.insertBefore(l,row)}
  if(kind==='inventory'){form.addEventListener('input',()=>{const total=(Number(form.elements.quantity.value)||0)*(Number(form.elements.estimated_unit_cost.value)||0);$('demand-estimate').textContent='Estimated total: ₹'+total.toLocaleString('en-IN',{minimumFractionDigits:2})})}
 });
 window.collegeAfterSubmit=async(form,data)=>{
  if(!data.id)return;
  const kind=form.action.endsWith('pio-reports')?'pio':form.action.split('/').pop();
  try{await call('/api/college/drafts/'+kind,'DELETE')}catch{}
  const feedback=form.querySelector('.create-feedback');const actions=make('div','','college-actions');actions.append(button('Preview / Print submitted record',()=>preview(kind,data.id,'letterhead')),button('Done',()=>location.reload()));feedback.after(actions);
  // Prevent accidental duplicate submission while the success preview is visible.
  form.querySelectorAll('input,select,textarea,button[type=submit]').forEach(el=>el.disabled=true);
 };
 const report=$('download-report'),dataset=$('download-dataset'),format=$('download-format');
 function reportLabel(){if(report)report.textContent=format?.value==='csv'?'Download CSV':'Preview / Print PDF'}
 dataset?.addEventListener('change',()=>{if(format&&dataset.value==='condemnations')format.value='pdf';if(format){const csv=format.querySelector('option[value=csv]');if(csv)csv.disabled=dataset.value==='condemnations'}reportLabel()});format?.addEventListener('change',reportLabel);
 report?.addEventListener('click',()=>{
  const p=new URLSearchParams({dataset:dataset.value,department:$('college-report-department').value,layout:$('college-report-layout').value});
  const duration=$('report-duration').value;if(duration==='custom'){if(!$('download-from').value||!$('download-to').value)return notify('Choose both dates.',true);p.set('date_from',$('download-from').value);p.set('date_to',$('download-to').value)}else p.set('period',duration);
  if(format.value==='csv'&&dataset.value!=='condemnations'){p.set('format','csv');location.href='/reports/download?'+p}else window.open('/reports/college?'+p,'_blank','noopener')
 });
 const condemn=$('college-condemnation');
 if(condemn){
  const list=$('condemn-list');
  async function refresh(){try{
   const {rows}=await call('/api/college/condemnations');list.replaceChildren();if(!rows.length){list.append(make('p','No condemnation requests yet.','muted'));return}
   const table=make('table');const head=make('tr');['Department','Item','Quantity','Description','Status','Actions'].forEach(t=>head.append(make('th',t)));table.append(head);
   rows.forEach(r=>{const tr=make('tr');[r.department,r.item,r.quantity,r.description,r.status].forEach(v=>tr.append(make('td',String(v))));const actions=make('td');actions.append(button('Preview',()=>preview('condemnations',r.id,'letterhead')));if(role==='Dean'&&r.status==='Pending'){['Approved','Rejected'].forEach(status=>actions.append(button(status==='Approved'?'Approve':'Reject',async()=>{if(!confirm(status+' this request?'))return;try{await call('/api/college/condemnations/'+r.id,'PATCH',{status});await refresh()}catch(e){notify(e.message,true)}})))}tr.append(actions);table.append(tr)});const wrap=make('div','','table-wrap');wrap.append(table);list.append(wrap);
  }catch(e){list.textContent=e.message}}
  $('condemn-add').addEventListener('click',()=>{
   const dialog=make('dialog','','modal record-dialog'),card=make('div','','modal-card'),form=make('form');card.append(make('h2','New condemnation request'),form);dialog.append(card);document.body.append(dialog);
   function field(name,label,type){const l=make('label',label);const i=make(type==='textarea'?'textarea':'input');if(type!=='textarea')i.type=type;i.name=name;i.required=true;l.append(i);form.append(l);return i}
   if(role==='Dean'){const l=make('label','Department'),s=make('select');s.name='department';Array.from($('college-report-department').options).filter(o=>o.value&&!['Civil','Electrical'].includes(o.value)).forEach(o=>s.append(o.cloneNode(true)));l.append(s);form.append(l)}
   field('item','Item name','text');const qty=field('quantity','Quantity','number');qty.min=1;field('description','Description / reason','textarea');if(role==='HOD'&&hasPin){const pin=field('pin','HOD PIN','password');pin.pattern='[0-9]{6}';pin.inputMode='numeric'}
   const actions=make('div','','college-actions');const submit=make('button','Submit','primary');submit.type='submit';actions.append(button('Cancel',()=>dialog.close()),submit);form.append(actions);dialog.addEventListener('close',()=>dialog.remove());
   form.addEventListener('submit',async e=>{e.preventDefault();try{await call('/api/college/condemnations','POST',Object.fromEntries(new FormData(form)));dialog.close();await refresh();notify('Condemnation submitted.')}catch(e){notify(e.message,true)}});dialog.showModal();dialog.classList.add('open');
  });refresh();
 }
})();
