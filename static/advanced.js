(() => {
'use strict';
const root=document.getElementById('adv-content'),tabs=document.getElementById('adv-tabs'),dialog=document.getElementById('adv-dialog'),body=document.getElementById('adv-dialog-content');
if(!root)return;
const e=(tag,cls,text)=>{const x=document.createElement(tag);if(cls)x.className=cls;if(text!==undefined)x.textContent=text;return x};
const button=(text,fn,primary=false)=>{const b=e('button',primary?'primary small':'secondary small',text);b.type='button';b.addEventListener('click',async()=>{try{await fn()}catch(err){toast(err.message,true)}});return b};
const link=(text,url)=>{const a=e('a','adv-link',text);a.href=url;return a};
const input=(type='text',placeholder='')=>{const x=e('input','adv-filter');x.type=type;x.placeholder=placeholder;return x};
const label=(text,control)=>{const l=e('label','',text);l.append(control);return l};
const pill=(text,style='')=>e('span','adv-badge '+style,text);
const box=(title,...children)=>{const x=e('div','adv-box');if(title)x.append(e('h4','',title));x.append(...children);return x};
const noData=(text='No records yet.')=>e('div','adv-empty',text);
const formatMoney=n=>new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR'}).format((n||0)/100);
const dateToday=()=>new Date().toLocaleDateString('en-CA',{timeZone:'Asia/Kolkata'});
let identity=null,selectedTab='',selectedOps='',mode='list',requestId=0;
const modules={assets:'Assets & maintenance',stock:'Stock inventory',purchases:'Purchasing',budgets:'Budgets',documents:'Documents'};
const kindNames={complaints:'Complaint',inventory:'Demand',pio:'PIU report'};
const actionNames={assign:'Approve / assign',reject:'Reject',start:'Start work',submit:'Submit for verification',verify:'Verify & close',return:'Return for rework'};
const allowed=m=>identity?.modules.includes(m);
async function api(path,options={}){
 const opts={...options};if(opts.body&&!(opts.body instanceof FormData)){opts.headers={'Content-Type':'application/json',...(opts.headers||{})};opts.body=JSON.stringify(opts.body)}
 const res=await erpFetch('/api/advanced'+path,opts);
 if(res.status===401){location.href='/';throw Error('Please sign in again.')}
 const data=await res.json();if(!res.ok)throw Error(data.error||'Request failed');return data;
}
function showDialog(title,...children){document.getElementById('adv-dialog-title').textContent=title;body.replaceChildren(...children);if(!dialog.open)dialog.showModal();}
dialog.querySelector('.adv-close').onclick=()=>dialog.close();dialog.addEventListener('click',ev=>{if(ev.target===dialog)dialog.close()});
function detail(obj,fields){const g=e('div','adv-detail');for(const [key,name] of fields){const cell=e('div');cell.append(e('span','',name),e('strong','',String(obj[key]??'—')||'—'));g.append(cell)}return g}
function table(headers,rows){if(!rows.length)return noData();const wrap=e('div','adv-table-wrap'),t=e('table','adv-table'),head=e('thead'),hr=e('tr');headers.forEach(h=>hr.append(e('th','',h)));head.append(hr);t.append(head);const tb=e('tbody');rows.forEach(cells=>{const tr=e('tr');cells.forEach(c=>{const td=e('td');td.append(c instanceof Node?c:document.createTextNode(String(c??'—')));tr.append(td)});tb.append(tr)});t.append(tb);wrap.append(t);return wrap}
function titleCell(title,subtitle){const x=e('div');x.append(e('div','adv-title',title),e('small','',subtitle));return x}
function toolbar(title,...actions){const x=e('div','adv-toolbar'),a=e('div','adv-actions');x.append(e('h3','',title));a.append(...actions);x.append(a);return x}
function select(options,value=''){const x=e('select');for(const option of options){const o=e('option','',typeof option==='string'?option:option.label);o.value=typeof option==='string'?option:option.value;x.append(o)}if(value!==undefined)x.value=value||x.options[0]?.value||'';return x}
function field(spec){const [key,name,type='text',opts,initial]=spec;let c;
 if(type==='select')c=select(opts||[],initial);else if(type==='textarea')c=e('textarea');else{c=e('input');c.type=type;if(type==='file')c.accept='application/pdf';if(type==='number')c.step='any';if(type==='password')c.autocomplete='new-password'}
 c.name=key;if(initial!==undefined&&type!=='select'&&type!=='file')c.value=initial;c.required=!key.endsWith('?');if(key.endsWith('?'))c.name=key.slice(0,-1);return [label(name,c),c];
}
function form(title,fields,submit,after,extra=[]){
 const f=e('form','adv-form'),controls={};for(const spec of fields){const [l,c]=field(spec);controls[c.name]=c;f.append(l)}f.append(...extra);const err=e('div','adv-err'),b=e('button','primary','Save');b.type='submit';f.append(err,b);
 f.addEventListener('submit',async ev=>{ev.preventDefault();if(!f.reportValidity())return;b.disabled=true;err.textContent='';try{await submit(Object.fromEntries(new FormData(f)),new FormData(f),controls);toast('Saved');if(after)await after();else{dialog.close();await render()}}catch(x){err.textContent=x.message}finally{b.disabled=false}});
 showDialog(title,f);return {f,controls};
}
async function init(){
 if(!identity)identity=await api('/bootstrap');
 const available=[];if(allowed('workflow'))available.push(['work','Work']);if(Object.keys(modules).some(allowed))available.push(['ops','Operations']);if(allowed('insights'))available.push(['insights','Insights']);if(allowed('search'))available.push(['search','Search']);if(allowed('governance'))available.push(['admin','Administration']);if(identity.role!=='Visitor'&&!identity.demo_role_login)available.push(['security','Security']);
 if(!available.some(([key])=>key===selectedTab))selectedTab=available[0][0];
 tabs.replaceChildren(...available.map(([key,title])=>{const b=button(title,()=>{selectedTab=key;render()});b.setAttribute('role','tab');b.setAttribute('aria-selected',String(key===selectedTab));b.className=key===selectedTab?'active':'';return b}));
}
async function render(){
 const seq=++requestId;root.replaceChildren(e('p','muted','Loading…'));
 try{await init();if(seq!==requestId)return;const tab=selectedTab;
 if(tab==='work')await renderWork(seq);else if(tab==='ops')await renderOps(seq);else if(tab==='insights')await renderInsights(seq);else if(tab==='search')renderSearch();else if(tab==='admin')await renderAdmin(seq);else await renderSecurity(seq);
 }catch(err){if(seq===requestId)root.replaceChildren(noData(err.message))}
}
document.querySelectorAll('[data-page="advanced"]').forEach(x=>x.addEventListener('click',()=>render()));
async function enter(tab){showPage('advanced');selectedTab=tab;await render()}

async function renderWork(seq){
 const data=await api('/work');if(seq!==requestId)return;let selected=new Set();const search=input('search','Search records…'),view=button(mode==='list'?'Board view':'List view',()=>{mode=mode==='list'?'board':'list';render()});const panel=e('div'),selection=e('span','adv-note');
 const bulk=button('Bulk actions',()=>bulkActions(data.rows.filter(r=>selected.has(r.kind+':'+r.record_id))),true);bulk.hidden=true;
 root.replaceChildren(toolbar('Assignments & approvals',search,view,selection,bulk),panel);
 function paint(){
  const q=search.value.trim().toLowerCase();const rows=data.rows.filter(r=>(r.title+' '+r.record_id+' '+r.department+' '+r.stage+' '+r.assignee).toLowerCase().includes(q));panel.replaceChildren();
  if(mode==='board'){
   const board=e('div','adv-board');for(const stage of ['Pending review','Assigned','In progress','Awaiting verification','Closed','Rejected']){
    const lane=e('section','adv-lane');lane.append(e('h4','',stage+' · '+rows.filter(x=>x.stage===stage).length));
    lane.addEventListener('dragover',ev=>{ev.preventDefault();lane.classList.add('over')});lane.addEventListener('dragleave',()=>lane.classList.remove('over'));
    lane.addEventListener('drop',async ev=>{ev.preventDefault();lane.classList.remove('over');try{const item=JSON.parse(ev.dataTransfer.getData('application/json'));const r=data.rows.find(x=>x.kind===item.kind&&x.record_id===item.id);if(!r)return;const target={'Assigned':'assign','In progress':r.stage==='Awaiting verification'?'return':'start','Awaiting verification':'submit','Rejected':'reject','Closed':'verify'}[stage];if(!target||!r.actions.includes(target))throw Error('This move is not authorized.');await workAction([r],target)}catch(err){toast(err.message,true)}});
    for(const r of rows.filter(x=>x.stage===stage)){const card=e('button','adv-task',r.title);card.type='button';card.append(e('small','',r.record_id+' · '+r.department),e('small','',r.due_date?'Due '+r.due_date:'No deadline'));if(r.overdue)card.append(pill('Overdue','bad'));card.onclick=()=>workDetail(r.kind,r.record_id);card.draggable=r.actions.length>0;card.addEventListener('dragstart',ev=>ev.dataTransfer.setData('application/json',JSON.stringify({kind:r.kind,id:r.record_id})));lane.append(card)}
    board.append(lane)
   }panel.append(board);
  }else panel.append(table(['','Record','Department','Stage','Assigned to','Deadline',''],rows.map(r=>{const c=e('input');c.type='checkbox';c.checked=selected.has(r.kind+':'+r.record_id);c.disabled=!r.actions.length&&identity.role!=='Dean';c.onchange=()=>{const k=r.kind+':'+r.record_id;c.checked?selected.add(k):selected.delete(k);selection.textContent=selected.size?selected.size+' selected':'';bulk.hidden=!selected.size};return [c,titleCell(r.title,r.record_id+' · '+kindNames[r.kind]),r.department,pill(r.stage,r.overdue?'bad':''),r.assignee||'Unassigned',r.due_date||'—',button('Open',()=>workDetail(r.kind,r.record_id))]})));
 }
 search.oninput=paint;paint();
}
async function bulkActions(rows){
 if(!rows.length)return;
 const actions=rows[0].actions.filter(x=>rows.every(r=>r.actions.includes(x)));
 const controls=actions.map(action=>button(actionNames[action],()=>workAction(rows,action),action==='assign'));
 if(identity.role==='Dean')controls.push(link('Export selected CSV','/api/advanced/work/export?'+new URLSearchParams(rows.map(r=>['item',r.kind+':'+r.record_id]))));
 if(!controls.length)throw Error('Selected records have no shared permitted action.');
 showDialog('Apply to '+rows.length+' records',...controls);
}
async function workAction(rows,action){
 const specs=[];
 if(action==='assign'){
  const ds=await Promise.all(rows.map(r=>api('/work/'+r.kind+'/'+r.record_id)));
  const common=ds[0].assignees.filter(x=>ds.every(d=>d.assignees.some(y=>y.username===x.username)));
  if(!common.length)throw Error('Select records that share an authorized assignee.');
  specs.push(['assignee','Responsible staff','select',common.map(x=>({value:x.username,label:x.name+' · '+x.username}))],['due_date','Deadline','date',null,dateToday()]);
 }
 if(identity.role==='HOD'&&['verify','return'].includes(action)) specs.push(['pin?','HOD PIN (if configured)','password']);
 specs.push([(action==='submit'||action==='return')?'note':'note?','Note / completion evidence','textarea']);
 form(actionNames[action],specs,async data=>api('/work/action',{method:'POST',body:{...data,action,items:rows.map(r=>({kind:r.kind,id:r.record_id}))}}));
}
async function workDetail(kind,id){
 const d=await api('/work/'+kind+'/'+id); const r=d.record,w=d.work;
 const info=detail({...r,...w},[['department','Department'],['category','Category'],['stage','Workflow'],['status','Record status'],['assignee','Responsible staff'],['due_date','Deadline']]);
 const actions=e('div','adv-actions');for(const a of d.actions)actions.append(button(actionNames[a],()=>workAction([{kind,record_id:id}],a),a==='assign'||a==='verify'));
 const comments=e('div','adv-small-list');for(const c of d.comments){const row=e('div','adv-comment');row.append(e('small','',c.author+' · '+c.created_at),e('p','',c.body));if(c.attachment)row.append(link('Download PDF','/api/advanced/files/comment/'+c.id));comments.append(row)}
 const content=[info,actions,box('Discussion',comments.children.length?comments:noData('No comments yet.'))];
 if(!r.archived)content.push(button('Add comment',()=>{const mention=select([{value:'',label:'No mention'},...d.mentions.map(x=>({value:x.username,label:x.name}))]);mention.name='mention';const x=form('Add comment',[['body','Comment','textarea'],['attachment?','Supporting PDF','file']],async(_,fd)=>{if(mention.value)fd.append('mention',mention.value);await api('/work/'+kind+'/'+id+'/comments',{method:'POST',body:fd})},()=>workDetail(kind,id),[label('Mention staff',mention)]);}));
 showDialog(r.subject||r.item||r.title, ...content);
}
document.getElementById('record-workflow-link')?.addEventListener('click',async ev=>{const {kind,id}=ev.currentTarget.dataset;window.erpCloseRecord();try{await enter('work');await workDetail(kind,id)}catch(err){toast(err.message,true)}});

function scopeOptions(module){
 // Actual department from /bootstrap is authoritative; user-created accounts need their assigned field.
 const allowedDeps=identity.role==='Dean'||identity.role==='Management'?identity.departments:[identity.department];
 const departments=module==='documents'&&identity.role==='Dean'?['All',...allowedDeps]:allowedDeps;
 return [['department','Department','select',departments.filter(Boolean)],['category','Category','select',identity.role==='Management'?[identity.management_category]:identity.categories]];
}
async function renderOps(seq){
 const available=Object.keys(modules).filter(allowed);if(!available.includes(selectedOps))selectedOps=available[0];
 const sub=e('div','adv-subtabs');available.forEach(m=>{const b=button(modules[m],()=>{selectedOps=m;render()});b.className=m===selectedOps?'active':'';sub.append(b)});
 const m=selectedOps,d=await api('/ops/'+m);if(seq!==requestId)return;
 const search=input('search','Filter records…'),items=e('div');const controls=[search];
 if(d.can_create)controls.push(button(m==='budgets'?'Set budget':'Add '+({assets:'asset',stock:'item',purchases:'request',documents:'document'}[m]),()=>createOperation(m),true));
 if(identity.role==='Dean')controls.push(link('Export CSV','/api/advanced/ops/'+m+'/export'));
 root.replaceChildren(sub,toolbar(modules[m],...controls),items);
 function paint(){const q=search.value.toLowerCase();const rows=d.rows.filter(r=>(r.title+' '+r.id+' '+r.department+' '+r.category).toLowerCase().includes(q));const columns={assets:['Asset','Department','State','Scheduled',''],stock:['Item','Department','Available','Alert level',''],purchases:['Purchase','Department','Amount','Status',''],budgets:['Budget','Department','Allocated','Remaining',''],documents:['Document','Department','Category','Uploaded','']};
 items.replaceChildren(table(columns[m],rows.map(r=>{
 const name=titleCell(r.title,r.id);const open=button('Open',()=>operationDetail(m,r.id));
 if(m==='assets')return[name,r.department,pill(r.state),r.maintenance.filter(x=>x.status==='Scheduled').length,open];
 if(m==='stock')return[name,r.department,r.quantity+' '+r.unit,pill(r.low_stock?'Low stock':'Healthy',r.low_stock?'bad':'good'),open];
 if(m==='purchases')return[name,r.department,formatMoney(r.amount),pill(r.status),open];
 if(m==='budgets')return[name,r.department,formatMoney(r.amount),formatMoney(r.remaining),open];
 return[name,r.department,r.category,r.created_at.slice(0,10),link('Download','/api/advanced/documents/'+r.id+'/download')];
 })))}search.oninput=paint;paint();
}
function createOperation(m){
 const specs=[['title','Name / title'],...scopeOptions(m)];
 if(m==='assets')specs.push(['serial?','Serial number'],['location?','Location'],['warranty_end?','Warranty expiry','date']);
 if(m==='stock')specs.push(['quantity','Opening quantity','number',null,0],['minimum','Minimum stock','number',null,0],['unit','Unit']);
 if(m==='purchases'||m==='budgets')specs.push(['year','Budget year','number',null,new Date().getFullYear()],['amount','Amount (₹)','number']);
 if(m==='purchases')specs.push(['notes?','Requirements / notes','textarea']);
 if(m==='documents')specs.push(['attachment','PDF document','file']);
 form(modules[m],specs,async(data,fd)=>api('/ops/'+m,{method:'POST',body:m==='documents'?fd:data}));
}
async function operationDetail(m,id){
 const data=await api('/ops/'+m),r=data.rows.find(x=>x.id===id);if(!r)throw Error('Record not available.');
 let children=[detail(r,[['id','ID'],['department','Department'],['category','Category']])];
 const refresh=()=>operationDetail(m,id);
 if(m==='assets'){
  children.push(detail(r,[['serial','Serial'],['location','Location'],['warranty_end','Warranty expiry'],['state','Asset state']]));
  const qr=e('img','adv-qr');qr.src='/api/advanced/assets/'+id+'/qr';qr.alt='QR code for '+r.title;
  const qbox=box('Equipment QR',qr,link('Open / print asset label','/api/advanced/assets/'+id+'/qr'));children.push(qbox);
  const actions=e('div','adv-actions');
  if(data.can_create){
   actions.append(button('Edit asset',()=>form('Edit asset',[['title','Name','text',null,r.title],['serial?','Serial','text',null,r.serial],['location?','Location','text',null,r.location],['warranty_end?','Warranty','date',null,r.warranty_end],['state','State','select',['Active','Under maintenance','Retired'],r.state]],d=>api('/assets/'+id,{method:'PATCH',body:d}),refresh)),button('Schedule maintenance',()=>form('Schedule maintenance',[['title','Maintenance work'],['due_date','Due date','date',null,dateToday()],['repeat_days','Repeat every days (0 = once)','number',null,0]],d=>api('/assets/'+id+'/maintenance',{method:'POST',body:d}),refresh),true));
  }
  if(allowed('complaints')&&['Dean','HOD'].includes(identity.role)&&!['Civil','Electrical'].includes(r.department))actions.append(button('Raise complaint',()=>form('Report equipment issue',[['subject','Subject','text',null,r.title+' issue'],['description','Description','textarea'],['priority','Priority','select',['Low','Medium','High','Urgent'],'Medium'],...(identity.role==='HOD'?[['pin?','HOD PIN (if configured)','password']]:[])],d=>api('/assets/'+id+'/complaint',{method:'POST',body:d})),true));
  children.push(actions,box('Maintenance schedule',table(['Work','Due','Repeat','Status',''],r.maintenance.map(x=>[x.title,x.due_date,x.repeat_days?x.repeat_days+' days':'Once',x.status,x.status==='Scheduled'&&data.can_create?button('Complete',()=>form('Complete maintenance',[['notes','Completion notes','textarea']],d=>api('/maintenance/'+x.id+'/complete',{method:'POST',body:d}),refresh)):'—']))),box('Maintenance history',table(['Completed','Notes','Staff'],r.history.map(x=>[x.completed_at,x.notes,x.actor]))));
 }else if(m==='stock'){
  children.push(detail(r,[['quantity','Available units'],['unit','Unit'],['minimum','Minimum quantity']]));
  if(data.can_create)children.push(button('Record movement',()=>form('Stock movement',[['delta','Quantity change (negative = consumption)','number'],['reason','Reason','textarea']],d=>api('/stock/'+id+'/movement',{method:'POST',body:d}),refresh),true));
  const hist=await api('/stock/'+id+'/movements');children.push(box('Movement history',table(['Change','Reason','Staff','Date'],hist.rows.map(x=>[x.delta,x.reason,x.actor,x.created_at]))));
 }else if(m==='purchases'){
  children.push(box('Purchase summary',e('p','',formatMoney(r.amount)+' · '+r.status+' · '+r.year),e('p','',r.notes||'No notes.')));
  children.push(box('Vendor quotations',table(['Vendor','Value','Notes'],r.quotes.map(x=>[x.vendor,formatMoney(x.amount),x.notes]))));
  const a=e('div','adv-actions');if(r.status==='Requested'&&['Dean','Management'].includes(identity.role))a.append(button('Add quotation',()=>form('Vendor quotation',[['vendor','Vendor'],['amount','Amount (₹)','number'],['notes?','Notes','textarea']],d=>api('/purchases/'+id+'/quote',{method:'POST',body:d}),refresh)));
  if(r.status==='Requested'&&identity.role==='Dean'){if(r.quotes.length)a.append(button('Approve quotation',()=>form('Approve purchase',[['quote_id','Selected quotation','select',r.quotes.map(x=>({value:x.id,label:x.vendor+' · '+formatMoney(x.amount)}))]],d=>api('/purchases/'+id+'/action',{method:'POST',body:{...d,action:'approve'}}),refresh),true));a.append(button('Reject',async()=>{await api('/purchases/'+id+'/action',{method:'POST',body:{action:'reject'}});await refresh()}))}
  if(r.status==='Approved'&&['Dean','Management'].includes(identity.role))a.append(button('Mark ordered',async()=>{await api('/purchases/'+id+'/action',{method:'POST',body:{action:'order'}});await refresh()},true));
  if(r.status==='Ordered'&&identity.role==='Dean')a.append(button('Mark paid',async()=>{await api('/purchases/'+id+'/action',{method:'POST',body:{action:'pay'}});await refresh()},true));
  children.push(a);
 }else if(m==='budgets'){children.push(box('Budget utilization',e('p','', 'Allocated: '+formatMoney(r.amount)),e('p','','Paid: '+formatMoney(r.spent)),e('p','','Committed: '+formatMoney(r.committed)),e('p','','Remaining: '+formatMoney(r.remaining))));}
 showDialog(r.title,...children);
}
window.erpOpenAdvancedRecord=async(m,id)=>{selectedOps=m;await enter('ops');await operationDetail(m,id)};
async function renderInsights(seq){
 const s=await api('/insights');if(seq!==requestId)return;const metrics=e('div','adv-metrics');
 for(const [k,name] of [['active','Active work'],['pending_approval','Pending review'],['overdue','Overdue'],['resolved','Resolved']]){const stat=e('div','adv-stat');stat.append(e('span','',name),e('strong','',s[k]));metrics.append(stat)}
 const dep=e('div','adv-small-list');for(const [name,stats] of Object.entries(s.departments)){const line=e('div');const pct=stats.total?Math.round(100*stats.resolved/stats.total):0;const progress=e('div','adv-progress'),bar=e('i');bar.style.width=pct+'%';progress.append(bar);line.append(e('p','',name+' · '+pct+'% resolution ('+stats.resolved+'/'+stats.total+')'),progress);dep.append(line)}
 const q=input('search','Ask about overdue work, stock or approvals…'),answer=e('p','adv-note','Ask a question about your authorized workspace.');const submit=button('Ask',async()=>{if(!q.value.trim())return;const d=await api('/assistant',{method:'POST',body:{question:q.value}});answer.textContent=d.answer},true);const row=e('div','adv-actions');row.append(q,submit);
 root.replaceChildren(toolbar('Performance & smart insights'),metrics,box('Department performance',dep.children.length?dep:noData()),box('Smart assistant',row,answer,e('small','adv-note','Local rule-based answers from your accessible records.')),box('Upcoming maintenance',table(['Activity','Due'],s.upcoming.map(x=>[x.title,x.date]))));
 if(allowed('stock'))root.append(box('Low-stock recommendations',table(['Item','Available','Suggested replenishment'],s.low_stock.map(x=>[x.title,x.quantity,x.suggested]))));
 if(allowed('assets'))root.append(box('Recurring equipment warnings',table(['Asset','Recent issues','Recommendation'],s.maintenance_risks.map(x=>[x.title,x.issues,x.reason]))));
}
function renderSearch(){
 const q=input('search','Search records, equipment, documents…'),results=e('div','adv-search-results');let generation=0;
 const go=async()=>{const current=++generation;if(q.value.trim().length<2){results.replaceChildren(noData('Enter at least two characters.'));return}try{const d=await api('/search?q='+encodeURIComponent(q.value));if(current!==generation)return;results.replaceChildren(table(['Item','Department','Workspace',''],d.rows.map(x=>[titleCell(x.title,x.id),x.department,x.kind?kindNames[x.kind]:modules[x.module],x.module==='documents'?link('Download','/api/advanced/documents/'+x.id+'/download'):button('Open',async()=>{if(x.kind){if(allowed('workflow'))await workDetail(x.kind,x.id);else{const d=await erpFetch('/api/records/'+x.kind+'/'+x.id);if(!d.ok)throw Error('Record unavailable');const {record}=await d.json();const row=e('tr');row.dataset.kind=x.kind;row.dataset.record=JSON.stringify(record);row.dataset.archived=String(!!record.archived);x.kind==='pio'?window.erpPIODetails(row):window.erpRecordDetails(row)}}else await operationDetail(x.module,x.id)})])))}catch(err){results.replaceChildren(noData(err.message))}};
 q.addEventListener('input',()=>{clearTimeout(q._timer);q._timer=setTimeout(go,250)});root.replaceChildren(toolbar('Search across your authorized records',q,button('Search',go,true)),results);
}
async function renderAdmin(seq){
 const d=await api('/accounts');if(seq!==requestId)return;
 const list=e('div'),sub=e('div','adv-subtabs');const accountsButton=button('Users & permissions',()=>{accountsButton.className='active';auditButton.className='';users()});const auditButton=button('Audit history',async()=>{accountsButton.className='';auditButton.className='active';await audits()});accountsButton.className='active';auditButton.className='';sub.append(accountsButton,auditButton);root.replaceChildren(sub,list);
 function permissionsControls(role,values){const grid=e('div','adv-checks');for(const m of d.roles[role]||[]){const c=e('input');c.type='checkbox';c.name='module';c.value=m;c.checked=values.includes(m);grid.append(label(m,c))}return grid}
 function addUser(){const role=select([{value:'HOD',label:'HOD'},{value:'PIO',label:'PIU'},{value:'Management',label:'Management'}]);role.name='role';const dep=select(identity.departments),cat=select(identity.categories);dep.name='department';cat.name='category';let checks=permissionsControls(role.value,d.roles[role.value]);const section=e('div','adv-form');section.append(label('Role',role),label('Department',dep),label('Management category',cat),e('strong','','Enabled modules'),checks);
 role.onchange=()=>{const values=role.value==='PIO'?['Civil','Electrical']:identity.departments.filter(x=>!['Civil','Electrical'].includes(x));dep.replaceChildren(...values.map(x=>{const o=e('option','',x);o.value=x;return o}));dep.parentNode.hidden=role.value==='Management';cat.parentNode.hidden=role.value!=='Management';const next=permissionsControls(role.value,d.roles[role.value]);checks.replaceWith(next);checks=next};form('Add staff account',[['username','Username'],['name','Full name'],['password','Initial password (12+ characters)','password']],async(data,fd)=>api('/accounts',{method:'POST',body:{...data,role:role.value,department:dep.value,category:cat.value,modules:fd.getAll('module')}}),null,[section]);role.onchange()}
 function editAccount(r){const checks=permissionsControls(r.role,r.modules),active=e('input');active.type='checkbox';active.checked=!!r.active;const reset=e('input');reset.type='checkbox';form('Manage '+r.name,[['name','Full name','text',null,r.name],['password?','New password (leave blank to keep)','password']],async(data,fd)=>{const update={name:data.name,active:active.checked,modules:fd.getAll('module'),reset_2fa:reset.checked};if(data.password)update.password=data.password;await api('/accounts/'+encodeURIComponent(r.username),{method:'PATCH',body:update})},null,[label('Active account',active),e('strong','','Enabled modules'),checks,label('Reset authenticator enrollment',reset)]);}
 function users(){list.replaceChildren(toolbar('Users & permissions',...(identity.demo_role_login?[]:[button('Add staff',addUser,true)])),table(['Name','Role','Scope','Access','2FA',''],d.rows.map(r=>[titleCell(r.name,r.username),r.role,r.department||r.management_category||'College-wide',pill(r.active?'Active':'Disabled',r.active?'good':'bad'),r.two_factor?'Enabled':'Off',r.role==='Dean'||identity.demo_role_login?'Protected':button('Manage',()=>editAccount(r))])))}
 async function audits(){const q=input('search','Filter by staff, record or module…'),result=e('div');const load=async()=>{const a=await api('/audit?q='+encodeURIComponent(q.value));result.replaceChildren(table(['Time','Actor','Record','Action',''],a.rows.map(r=>[r.created_at,r.actor,r.entity+' · '+r.record_id,pill(r.action),button('Details',()=>showDialog('Audit entry',box('Before',e('p','',r.before_json?JSON.stringify(JSON.parse(r.before_json),null,2):'—')),box('After',e('p','',r.after_json?JSON.stringify(JSON.parse(r.after_json),null,2):'—'))))])))};q.oninput=()=>load();list.replaceChildren(toolbar('Audit history',q),result);await load()}
 users();
}
async function renderSecurity(seq){
 const d=await api('/2fa');if(seq!==requestId)return;const content=[e('p','',d.enabled?'Two-factor authentication is enabled for your account.':'Protect your account with a time-based authenticator code.'),pill(d.enabled?'Enabled':'Not enabled',d.enabled?'good':'')];
 if(!d.enabled)content.push(button('Set up authenticator',()=>form('Verify your password',[['password','Current password','password']],async data=>{const s=await api('/2fa/setup',{method:'POST',body:data});const code=e('code','',s.secret);const hint=box('Authenticator setup',e('p','','Add a time-based account in your authenticator app using this setup key.'),code,e('p','adv-note',s.uri));form('Confirm authenticator',[['code','Current 6-digit code']],data=>api('/2fa/confirm',{method:'POST',body:data}),()=>{location.href='/';},[hint])},()=>{}),true));
 else content.push(e('p','adv-note','If you lose the authenticator, contact the Dean (Dean account recovery uses the hosting console).'));
 root.replaceChildren(toolbar('Account security'),box('Two-factor authentication',...content));
}
document.getElementById('adv-suggest')?.addEventListener('click',async()=>{
 const f=document.querySelector('#complaint-modal form'),result=document.getElementById('adv-suggestion');
 try{const d=await api('/suggest',{method:'POST',body:{subject:f.elements.subject.value,description:f.elements.description.value}});result.hidden=false;result.replaceChildren(e('p','',d.category+' · '+d.priority),button('Use suggestion',()=>{f.elements.category.value=d.category;f.elements.priority.value=d.priority;toast('Suggestion applied')}));if(d.duplicates.length)result.append(e('p','','Possible duplicates: '+d.duplicates.map(x=>x.id+' '+x.title).join('; ')))}catch(err){result.hidden=false;result.textContent=err.message}
});
let installEvent=null;window.addEventListener('beforeinstallprompt',ev=>{ev.preventDefault();installEvent=ev;document.getElementById('adv-install').hidden=false});document.getElementById('adv-install').onclick=async()=>{if(installEvent){await installEvent.prompt();installEvent=null;document.getElementById('adv-install').hidden=true}};
if('serviceWorker' in navigator&&(location.protocol==='https:'||['localhost','127.0.0.1'].includes(location.hostname)))navigator.serviceWorker.register('/service-worker.js').catch(()=>{});
const asset=new URLSearchParams(location.search).get('asset');if(asset){enter('ops').then(async()=>{if(!allowed('assets'))throw Error('Asset access is restricted.');selectedOps='assets';await render();await operationDetail('assets',asset)}).catch(err=>toast(err.message,true))}
})();
