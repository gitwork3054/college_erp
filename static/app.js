const pages=document.querySelectorAll('.page');
const titles={advanced:['Workspace','Manage your work, resources and insights.'],overview:['Your campus. One dashboard.','Everything you need, just a click away.'],complaints:['Complaints','Track and manage department complaints.'],inventory:['Inventory Requests','Manage departmental inventory requests.'],'pio-reports':['PIO Reports','Civil and Electrical demand and calendar reports.'],notifications:['Notifications','In-app alerts, email and SMS preferences.'],reports:['Reports & Analytics','Detailed demand, calendar and department analytics.'],departments:['Departments','College-wide department overview.'],settings:['Settings','Personalize language and display preferences.'],archives:['Archives','Deleted and completed records are stored here.']};
const gu={
'Management System':'વ્યવસ્થાપન સિસ્ટમ','MAIN MENU':'મુખ્ય મેનૂ','MANAGEMENT':'વ્યવસ્થાપન','Dashboard':'ડેશબોર્ડ','Dean Dashboard':'ડીન ડેશબોર્ડ','HOD Dashboard':'વિભાગાધ્યક્ષ ડેશબોર્ડ','Complaints':'ફરિયાદો','Inventory Requests':'સામગ્રી માંગણીઓ','Reports':'અહેવાલો','Reports & Analytics':'અહેવાલ અને વિશ્લેષણ','Departments':'વિભાગો','Settings':'સેટિંગ્સ','Logout':'લૉગઆઉટ','Overview of college operations and recent activity.':'કોલેજની કામગીરી અને તાજેતરની પ્રવૃત્તિનું અવલોકન.','Track and manage department complaints.':'વિભાગીય ફરિયાદો તપાસો અને સંચાલિત કરો.','Manage departmental inventory requests.':'વિભાગીય સામગ્રી માંગણીઓ સંચાલિત કરો.','Department-wise performance and request analytics.':'વિભાગવાર કામગીરી અને માંગણી વિશ્લેષણ.','College-wide department overview.':'સમગ્ર કોલેજના વિભાગોનું અવલોકન.','Personalize language and display preferences.':'ભાષા અને ડિસ્પ્લે પસંદગીઓ નક્કી કરો.','WELCOME BACK':'ફરી સ્વાગત છે','Monitor requests and activities across all departments.':'બધા વિભાગોની માંગણીઓ અને પ્રવૃત્તિઓનું નિરીક્ષણ કરો.','Manage requests and activities for your department.':'તમારા વિભાગની માંગણીઓ અને પ્રવૃત્તિઓ સંચાલિત કરો.','Total Complaints':'કુલ ફરિયાદો','Pending':'બાકી','Resolved':'ઉકેલાયેલ','Recent Complaints':'તાજેતરની ફરિયાદો','Click any complaint to preview full details.':'સંપૂર્ણ વિગતો માટે કોઈપણ ફરિયાદ પર ક્લિક કરો.','View All':'બધું જુઓ','Complaint Control Centre':'ફરિયાદ નિયંત્રણ કેન્દ્ર','Click a row to preview, update or manage the complaint.':'ફરિયાદ જોવા, સુધારવા અથવા સંચાલિત કરવા પંક્તિ પર ક્લિક કરો.','+ New Complaint':'+ નવી ફરિયાદ','All Status':'બધી સ્થિતિ','Inventory Control Centre':'સામગ્રી નિયંત્રણ કેન્દ્ર','Review inventory needs and current request status.':'સામગ્રીની જરૂરિયાતો અને માંગણી સ્થિતિ તપાસો.','+ New Request':'+ નવી માંગણી','Complaint ID':'ફરિયાદ ID','Request ID':'માંગણી ID','Department':'વિભાગ','Category':'શ્રેણી','Subject':'વિષય','Priority':'પ્રાથમિકતા','Status':'સ્થિતિ','Date':'તારીખ','Item':'વસ્તુ','Quantity':'જથ્થો','Under Review':'સમીક્ષા હેઠળ','Received':'પ્રાપ્ત','Approved':'મંજૂર','Rejected':'નકારેલ','Completed':'પૂર્ણ','Low':'ઓછી','Medium':'મધ્યમ','High':'ઉચ્ચ','Urgent':'તાત્કાલિક','Anatomy':'શરીરરચના વિજ્ઞાન','Physiology':'શરીરક્રિયા વિજ્ઞાન','Biochemistry':'જીવરસાયણ વિજ્ઞાન','Pathology':'રોગવિજ્ઞાન','Microbiology':'સૂક્ષ્મજીવ વિજ્ઞાન','Pharmacology':'ઔષધ વિજ્ઞાન','Equipment':'ઉપકરણ','IT':'આઈટી','Maintenance':'જાળવણી','Infrastructure':'માળખાકીય સુવિધા','Safety':'સલામતી','Other':'અન્ય','Department Management':'વિભાગ વ્યવસ્થાપન','Click a department to view its complaints.':'વિભાગની ફરિયાદો જોવા તેના પર ક્લિક કરો.','complaints':'ફરિયાદો','requests':'માંગણીઓ','Download Report':'અહેવાલ ડાઉનલોડ કરો','Download CSV':'CSV ડાઉનલોડ કરો','Complaint Resolution':'ફરિયાદ ઉકેલ','Inventory Approval':'સામગ્રી મંજૂરી','Approved requests':'મંજૂર માંગણીઓ','Departments Covered':'આવરી લેવાયેલા વિભાગો','Role-based visibility enabled':'ભૂમિકા આધારિત દૃશ્યતા સક્રિય છે','Interface Preferences':'ઇન્ટરફેસ પસંદગીઓ','Language':'ભાષા','Display Density':'ડિસ્પ્લે ઘનતા','Comfortable':'આરામદાયક','Compact':'સંકુચિત','Font Size':'ફૉન્ટનું કદ','Font Weight':'ફૉન્ટની જાડાઈ','Small':'નાનું','Medium':'મધ્યમ','Large':'મોટું','Extra Large':'ખૂબ મોટું','Normal':'સામાન્ય','Bold':'ઘાટું','Extra Bold':'ખૂબ ઘાટું','Ask before deleting records':'રેકોર્ડ કાઢતા પહેલાં પુષ્ટિ પૂછો','Save Preferences':'પસંદગીઓ સાચવો','Secure Role-Based Access':'સુરક્ષિત ભૂમિકા આધારિત ઍક્સેસ','Your session and department permissions are protected.':'તમારું સત્ર અને વિભાગીય પરવાનગીઓ સુરક્ષિત છે.','Raise New Complaint':'નવી ફરિયાદ નોંધાવો','Description':'વર્ણન','Supporting PDF (Optional)':'આધાર PDF (વૈકલ્પિક)','Submit Complaint':'ફરિયાદ સબમિટ કરો','New Inventory Request':'નવી સામગ્રી માંગણી','Reason':'કારણ','Submit Inventory Request':'સામગ્રી માંગણી સબમિટ કરો','Dean Remarks':'ડીનની નોંધ','Delete':'કાઢી નાખો','Save Changes':'ફેરફારો સાચવો','Search complaints...':'ફરિયાદો શોધો...','Settings saved.':'સેટિંગ્સ સાચવવામાં આવી.','Record updated successfully.':'રેકોર્ડ સફળતાપૂર્વક અપડેટ થયો.','Record deleted.':'રેકોર્ડ કાઢી નાખ્યો.','Only PDF attachments are allowed.':'માત્ર PDF ફાઇલ જોડવાની મંજૂરી છે.','Archives':'આર્કાઇવ્સ','Deleted and completed records are stored here.':'કાઢી નાખેલા અને પૂર્ણ થયેલા રેકોર્ડ અહીં સંગ્રહિત છે.','Archived Complaints':'આર્કાઇવ કરેલી ફરિયાદો','Archived Inventory Requests':'આર્કાઇવ કરેલી સામગ્રી માંગણીઓ','Archive Reason':'આર્કાઇવ કારણ','Archived On':'આર્કાઇવ તારીખ','Deleted':'કાઢી નાખેલ','Not recorded':'નોંધાયેલ નથી'};
let language=localStorage.getItem('erpLanguage')||'en', currentRecord=null, currentKind=null;
Object.assign(gu,{
  'PIO Reports':'PIO અહેવાલો','Civil and Electrical demand and calendar reports.':'સિવિલ અને ઇલેક્ટ્રિકલ માંગ અને કેલેન્ડર અહેવાલો.','Notifications':'સૂચનાઓ','In-app alerts, email and SMS preferences.':'ઇન-ઍપ ચેતવણીઓ, ઈમેલ અને SMS પસંદગીઓ.','Detailed demand, calendar and department analytics.':'વિગતવાર માંગ, કેલેન્ડર અને વિભાગીય વિશ્લેષણ.','PIO Demands':'PIO માંગણીઓ','Civil and Electrical requirements':'સિવિલ અને ઇલેક્ટ્રિકલ જરૂરિયાતો','Calendar Items':'કેલેન્ડર વસ્તુઓ','Scheduled PIO work':'નિર્ધારિત PIO કાર્ય','Department Letterhead':'વિભાગ લેટરહેડ','All Departments':'બધા વિભાગો','Report Type':'અહેવાલ પ્રકાર','All Types':'બધા પ્રકારો','From Date':'શરૂઆત તારીખ','To Date':'અંત તારીખ','To':'પ્રતિ','Reminder':'રીમાઇન્ડર','Last Week':'ગયા અઠવાડિયે','Download Letterhead PDF':'લેટરહેડ PDF ડાઉનલોડ કરો','PIO Civil & Electrical Reports':'PIO સિવિલ અને ઇલેક્ટ્રિકલ અહેવાલો','Inter-connected demand and calendar management.':'આંતરજોડાયેલ માંગ અને કેલેન્ડર વ્યવસ્થાપન.','+ New PIO Report':'+ નવો PIO અહેવાલ','Search PIO reports...':'PIO અહેવાલો શોધો...','Report ID':'અહેવાલ ID','Type':'પ્રકાર','Title':'શીર્ષક','Details':'વિગતો','Report Date':'અહેવાલ તારીખ','Reminder Date':'રીમાઇન્ડર તારીખ','Notification Centre':'સૂચના કેન્દ્ર','Mark All Read':'બધું વાંચેલું કરો','No notifications yet.':'હજુ સુધી કોઈ સૂચના નથી.','Notification Preferences':'સૂચના પસંદગીઓ','Configure in-app, email and SMS alerts.':'ઇન-ઍપ, ઈમેલ અને SMS ચેતવણીઓ ગોઠવો.','Email Address':'ઈમેલ સરનામું','Mobile Number':'મોબાઇલ નંબર','In-app notifications':'ઇન-ઍપ સૂચનાઓ','Email notifications':'ઈમેલ સૂચનાઓ','SMS notifications':'SMS સૂચનાઓ','Save Notification Settings':'સૂચના સેટિંગ્સ સાચવો','Email/SMS delivery activates after administrator credentials are configured.':'એડમિનિસ્ટ્રેટર વિગતો ગોઠવ્યા પછી ઈમેલ/SMS સેવા સક્રિય થશે.','New PIO Report':'નવો PIO અહેવાલ','PIO Department':'PIO વિભાગ','Submit PIO Report':'PIO અહેવાલ સબમિટ કરો','Demand':'માંગ','Calendar':'કેલેન્ડર','Civil':'સિવિલ','Electrical':'ઇલેક્ટ્રિકલ','Pipe':'પાઇપ','Flooring':'ફ્લોરિંગ','Civil Work':'સિવિલ કાર્ય','Fan':'પંખો','Plug':'પ્લગ','Switchboard':'સ્વિચબોર્ડ','Notification preferences saved.':'સૂચના પસંદગીઓ સાચવવામાં આવી.','Notifications marked as read.':'સૂચનાઓ વાંચેલી તરીકે ચિહ્નિત થઈ.'
  ,'Download Reports':'અહેવાલો ડાઉનલોડ કરો','Select a duration or choose custom calendar dates.':'સમયગાળો પસંદ કરો અથવા કસ્ટમ કેલેન્ડર તારીખો પસંદ કરો.','Choose records, duration and final file format.':'રેકોર્ડ, સમયગાળો અને અંતિમ ફાઇલ ફોર્મેટ પસંદ કરો.','Records':'રેકોર્ડ','File Format':'ફાઇલ ફોર્મેટ','Download Report':'અહેવાલ ડાઉનલોડ કરો','Duration':'સમયગાળો','Last 15 Days':'છેલ્લા 15 દિવસ','Last 30 Days':'છેલ્લા 30 દિવસ','Last 60 Days':'છેલ્લા 60 દિવસ','Custom Dates':'કસ્ટમ તારીખો','Live activity from your department and the Dean office.':'તમારા વિભાગ અને ડીન ઓફિસની લાઇવ પ્રવૃત્તિ.','Management View':'વ્યવસ્થાપન દૃશ્ય','This record is read-only for the assigned management team.':'આ રેકોર્ડ સોંપાયેલ વ્યવસ્થાપન ટીમ માટે ફક્ત વાંચવા યોગ્ય છે.'
});
Object.assign(gu,{'Your campus. One dashboard.':'તમારું કેમ્પસ. એક ડેશબોર્ડ.','Everything you need, just a click away.':'તમને જરૂરી બધું, માત્ર એક ક્લિક દૂર.','Inventory':'સામગ્રી','Review and resolve issues':'ફરિયાદો તપાસો અને ઉકેલો','Manage requests and approvals':'માંગણીઓ અને મંજૂરીઓ સંચાલિત કરો','Turn campus data into insights':'કેમ્પસના ડેટાનું વિશ્લેષણ કરો','Connect every department':'દરેક વિભાગને જોડો','Users & Access':'વપરાશકર્તા અને ઍક્સેસ','View HOD and management accounts':'વિભાગાધ્યક્ષ અને મેનેજમેન્ટ ખાતાં જુઓ','Monthly Sign-off':'માસિક સમીક્ષા','Review monthly submissions':'માસિક રજૂઆતોની સમીક્ષા કરો','My Account':'મારું ખાતું','Department Activity':'વિભાગીય પ્રવૃત્તિ','Manage your interface and alerts':'ઇન્ટરફેસ અને સૂચનાઓ સંચાલિત કરો'});
const original=new WeakMap();
function t(value){return language==='gu'?(gu[value]||value):value}
function applyLanguage(){
  document.documentElement.lang=language==='gu'?'gu':'en';
  document.querySelectorAll('option').forEach(el=>{if(!el.hasAttribute('value'))el.value=el.textContent.trim();if(!el.dataset.original)el.dataset.original=el.textContent.trim()});
  document.querySelectorAll('[data-i18n]').forEach(el=>{if(!original.has(el))original.set(el,el.textContent.trim());el.textContent=t(original.get(el))});
  document.querySelectorAll('[data-value]').forEach(el=>el.textContent=t(el.dataset.value));
  document.querySelectorAll('[data-i18n-placeholder]').forEach(el=>el.placeholder=t(el.dataset.i18nPlaceholder));
  document.querySelectorAll('option').forEach(el=>{el.textContent=t(el.dataset.original)});
  const active=document.querySelector('.page.active-page'); if(active) setHeader(active.id);
}
function setHeader(id){const pair=titles[id]||titles.overview;document.getElementById('page-title').textContent=t(pair[0]);document.getElementById('page-subtitle').textContent=t(pair[1])}
function showPage(id,filter){if(!document.querySelector('.nav[data-page="'+id+'"]'))return;pages.forEach(p=>p.classList.toggle('active-page',p.id===id));document.querySelectorAll('.nav').forEach(n=>n.classList.toggle('active',n.dataset.page===id));setHeader(id);if(id==='complaints'&&filter){document.getElementById('complaint-status').value=filter;filterComplaints()}window.scrollTo({top:0,behavior:'smooth'})}
document.querySelectorAll('[data-page]').forEach(n=>n.addEventListener('click',()=>showPage(n.dataset.page,n.dataset.filter)));
function updateClock(){const clock=document.getElementById('clock');if(!clock)return;clock.textContent=new Intl.DateTimeFormat(language==='gu'?'gu-IN':'en-IN',{dateStyle:'medium',timeStyle:'short'}).format(new Date())}updateClock();setInterval(updateClock,30000);
let modalReturnFocus=null;function openModal(id){if(['complaint-modal','inventory-modal','pio-modal'].includes(id)&&window.erpOpenCreate){window.erpOpenCreate(id);return}const modal=document.getElementById(id);if(!modal)return;modalReturnFocus=document.activeElement;modal.classList.add('open');modal.setAttribute('role','dialog');modal.setAttribute('aria-modal','true');document.body.classList.add('modal-open');modal.querySelector('.close')?.focus()}
function closeModal(id){if(['complaint-modal','inventory-modal','pio-modal'].includes(id)&&window.erpCloseCreate){window.erpCloseCreate(id);return}if(id==='pio-detail-modal'&&window.erpClosePIO){window.erpClosePIO();return}if(id==='department-modal'&&window.erpCloseDepartment){window.erpCloseDepartment();return}if(id==='detail-modal'&&window.erpCloseRecord){window.erpCloseRecord();return}document.getElementById(id)?.classList.remove('open');document.body.classList.remove('modal-open');modalReturnFocus?.focus()}
function toast(message,error=false){const box=document.getElementById('toast');box.textContent=t(message);box.classList.toggle('error',error);box.classList.add('show');setTimeout(()=>box.classList.remove('show'),2800)}
window.openModal=openModal;window.closeModal=closeModal;
document.querySelectorAll('.api-form').forEach(form=>form.addEventListener('submit',async e=>{e.preventDefault();const button=form.querySelector('[type=submit]');button.disabled=true;try{const response=await erpFetch(form.action,{method:'POST',body:new FormData(form)});const data=await response.json();if(!response.ok)throw new Error(data.error);toast(data.message);setTimeout(()=>location.reload(),650)}catch(error){toast(error.message,true)}finally{button.disabled=false}}));
function escapeDetail(value){return String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function detailRow(label,value){return `<div class="detail-row"><span>${escapeDetail(t(label))}</span><strong>${escapeDetail(value||'—')}</strong></div>`}
function openRecord(row){
  currentRecord=JSON.parse(row.dataset.record);currentKind=row.dataset.kind;
  document.getElementById('detail-title').textContent=`${currentRecord.id} • ${currentKind==='complaints'?t('Complaints'):t('Inventory Requests')}`;
  let html=detailRow('Department',t(currentRecord.department))+detailRow('Category',t(currentRecord.category))+detailRow(currentKind==='complaints'?'Subject':'Item',currentKind==='complaints'?currentRecord.subject:currentRecord.item)+detailRow('Priority',t(currentRecord.priority))+detailRow('Status',t(currentRecord.status))+detailRow('Date',currentRecord.date)+detailRow(currentKind==='complaints'?'Description':'Reason',currentRecord.description||currentRecord.reason)+detailRow('Dean Remarks',currentRecord.remarks);
  if(currentKind==='inventory')html+=detailRow('Quantity',currentRecord.quantity);
  const archived=row.dataset.archived==='true';
  if(archived)html+=detailRow('Archive Reason',t(currentRecord.archive_reason))+detailRow('Archived On',currentRecord.archived_at||t('Not recorded'));
  if(currentRecord.attachment)html+=`<a class="attachment-link" target="_blank" href="/attachments/${encodeURIComponent(currentRecord.attachment)}">PDF • ${currentRecord.attachment.split('_').slice(1).join('_')}</a>`;
  document.getElementById('detail-content').innerHTML=html;
  document.querySelector('#detail-modal .admin-update')?.classList.toggle('archive-readonly',archived);
  const status=document.getElementById('detail-status'),remarks=document.getElementById('detail-remarks');
  if(status)status.value=currentRecord.status;if(remarks)remarks.value=currentRecord.remarks||'';
  const primary=document.getElementById('hod-primary-field'),secondary=document.getElementById('hod-secondary-field'),detail=document.getElementById('hod-detail-field'),priority=document.getElementById('hod-priority');
  if(primary){
    const complaint=currentKind==='complaints';
    document.getElementById('hod-primary-label').textContent=t(complaint?'Subject':'Item');
    document.getElementById('hod-secondary-label').textContent=t(complaint?'Category':'Quantity');
    document.getElementById('hod-detail-label').textContent=t(complaint?'Description':'Reason');
    secondary.type=complaint?'text':'number';secondary.min=complaint?'':'1';
    primary.value=complaint?currentRecord.subject:currentRecord.item;
    secondary.value=complaint?currentRecord.category:currentRecord.quantity;
    detail.value=complaint?currentRecord.description:currentRecord.reason;
    priority.value=currentRecord.priority;
  }
  openModal('detail-modal');
}
// Record opening is handled by the direct native-dialog layer in dashboard.html.
async function mutate(method){
  if(!currentRecord)return;
  const options={method,headers:{'Content-Type':'application/json'}};
  if(method==='PATCH'){
    if(window.erpUser.role==='Dean')options.body=JSON.stringify({status:document.getElementById('detail-status').value,remarks:document.getElementById('detail-remarks').value});
    else{
      const primary=document.getElementById('hod-primary-field').value,secondary=document.getElementById('hod-secondary-field').value,detail=document.getElementById('hod-detail-field').value,priority=document.getElementById('hod-priority').value;
      options.body=JSON.stringify(currentKind==='complaints'?{subject:primary,category:secondary,description:detail,priority}:{item:primary,quantity:secondary,reason:detail,priority});
    }
  }
  const response=await erpFetch(`/api/${currentKind}/${currentRecord.id}`,options),data=await response.json();if(!response.ok)throw new Error(data.error);toast(data.message);setTimeout(()=>location.reload(),600)
}


function filterComplaints(){const q=document.getElementById('complaint-search').value.toLowerCase(),status=document.getElementById('complaint-status').value;document.querySelectorAll('#complaints .record-row').forEach(row=>{const record=JSON.parse(row.dataset.record);row.hidden=!(JSON.stringify(record).toLowerCase().includes(q)&&(status==='all'||record.status===status))})}
document.getElementById('complaint-search').addEventListener('input',filterComplaints);document.getElementById('complaint-status').addEventListener('change',filterComplaints);
// Department cards open their direct department record popup.
function filterPio(){const q=(document.getElementById('pio-search')?.value||'').toLowerCase(),type=document.getElementById('pio-type')?.value||'all',selectedDate=document.getElementById('pio-date')?.value||'';document.querySelectorAll('#pio-reports .pio-row').forEach(row=>{const record=JSON.parse(row.dataset.record);row.hidden=!(JSON.stringify(record).toLowerCase().includes(q)&&(type==='all'||record.report_type===type)&&(!selectedDate||record.report_date===selectedDate))})}
document.getElementById('pio-search')?.addEventListener('input',filterPio);document.getElementById('pio-type')?.addEventListener('change',filterPio);document.getElementById('pio-date')?.addEventListener('change',filterPio);
// PIO rows use the independent creator-permission dialog.
const pioDepartment=document.getElementById('pio-department'),pioCategory=document.getElementById('pio-category');const pioOptions={Civil:['Pipe','Flooring','Civil Work'],Electrical:['Fan','Plug','Switchboard']};function refreshPioCategories(){if(!pioDepartment||!pioCategory)return;pioCategory.innerHTML=(pioOptions[pioDepartment.value]||[]).map(item=>`<option value="${item}" data-original="${item}">${t(item)}</option>`).join('')}pioDepartment?.addEventListener('change',refreshPioCategories);
document.querySelector('#pio-modal input[name="report_date"]')?.setAttribute('value',new Date().toISOString().slice(0,10));
const reportDuration=document.getElementById('report-duration'),downloadFrom=document.getElementById('download-from'),downloadTo=document.getElementById('download-to');
function syncReportDuration(){if(!reportDuration)return;const custom=reportDuration.value==='custom';document.querySelectorAll('.custom-date').forEach(el=>el.classList.toggle('visible',custom))}
reportDuration?.addEventListener('change',syncReportDuration);downloadFrom?.addEventListener('change',syncReportDuration);downloadTo?.addEventListener('change',syncReportDuration);syncReportDuration();
document.getElementById('download-report')?.addEventListener('click',()=>{const params=new URLSearchParams({dataset:document.getElementById('download-dataset').value,format:document.getElementById('download-format').value});if(reportDuration.value==='custom'){if(!downloadFrom.value||!downloadTo.value)return toast(language==='gu'?'બંને કસ્ટમ તારીખો પસંદ કરો.':'Select both custom dates.',true);params.set('date_from',downloadFrom.value);params.set('date_to',downloadTo.value)}else params.set('period',reportDuration.value);window.location.href=`/reports/download?${params}`});
document.getElementById('mark-read')?.addEventListener('click',async()=>{const response=await erpFetch('/api/notifications/read',{method:'POST'}),data=await response.json();if(response.ok){toast(data.message);setTimeout(()=>location.reload(),500)}else toast(data.error,true)});
let lastUnread=Number(document.querySelector('.nav-count')?.textContent||0);
async function openNotification(kind,id){
  if(!kind||!id)return;
  try{
    if(['assets','stock','purchases','budgets','documents'].includes(kind)&&window.erpOpenAdvancedRecord){await window.erpOpenAdvancedRecord(kind,id);return;}
    const response=await erpFetch('/api/records/'+encodeURIComponent(kind)+'/'+encodeURIComponent(id));
    if(!response.ok)throw Error('Record unavailable');
    const {record}=await response.json();const page=kind==='pio'?'pio-reports':kind;
    const row=document.createElement('tr');row.dataset.kind=kind;row.dataset.record=JSON.stringify(record);row.dataset.archived=String(Boolean(record.archived));
    showPage(record.archived?'archives':page);
    if(kind==='pio')window.erpPIODetails(row);else window.erpRecordDetails(row);
  }catch(error){toast(language==='gu'?'આ રેકોર્ડ ઉપલબ્ધ નથી.':'This record is no longer available.',true)}
}
document.getElementById('notification-list')?.addEventListener('click',event=>{const item=event.target.closest('.notification-item');if(item)openNotification(item.dataset.kind,item.dataset.recordId)});
document.getElementById('notification-list')?.addEventListener('keydown',event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();const item=event.target.closest('.notification-item');if(item)openNotification(item.dataset.kind,item.dataset.recordId)}});
async function refreshNotifications(){
  try{
    const response=await erpFetch('/api/notifications');if(!response.ok)return;const data=await response.json();
    const headerDot=document.getElementById('header-unread');if(headerDot)headerDot.hidden=!data.unread;
    const nav=document.querySelector('.nav[data-page="notifications"]');let badge=nav?.querySelector('.nav-count');
    if(data.unread&&!badge){badge=document.createElement('em');badge.className='nav-count';nav.appendChild(badge)}
    if(badge){badge.textContent=data.unread;badge.hidden=!data.unread}
    const list=document.getElementById('notification-list');
    if(list){
      list.replaceChildren();
      if(!data.notifications.length){const empty=document.createElement('div');empty.className='empty-state';empty.textContent=t('No notifications yet.');list.append(empty)}
      for(const item of data.notifications){
        const article=document.createElement('article');article.className='notification-item event-'+(item.event_type||'update')+(item.is_read?'':' unread');
        article.dataset.kind=item.record_type||'';article.dataset.recordId=item.record_id||'';article.tabIndex=0;
        const dot=document.createElement('span');dot.textContent='●';const detail=document.createElement('div');const message=document.createElement('strong');message.textContent=item.message;
        const stamp=document.createElement('small');stamp.textContent=item.created_at;detail.append(message,stamp);const arrow=document.createElement('i');arrow.textContent='›';article.append(dot,detail,arrow);list.append(article)
      }
    }
    if(data.unread>lastUnread)toast(language==='gu'?'નવી પ્રવૃત્તિ સૂચના મળી.':'New activity notification received.');lastUnread=data.unread;
  }catch(error){/* Keep the interface usable during a temporary network interruption. */}
}
setInterval(refreshNotifications,15000);
const notifyEmail=document.getElementById('notify-email'),notifyMobile=document.getElementById('notify-mobile'),notifyInapp=document.getElementById('notify-inapp'),notifyEmailEnabled=document.getElementById('notify-email-enabled'),notifySmsEnabled=document.getElementById('notify-sms-enabled');
for(const key of ['erpNotifyEmail','erpNotifyMobile','erpNotifyInapp','erpNotifyEmailEnabled','erpNotifySmsEnabled'])localStorage.removeItem(key);
if(notifyEmail){
 const prefs=window.erpNotificationSettings||{};
 notifyEmail.value=prefs.email||'';notifyMobile.value=prefs.mobile||'';notifyInapp.checked=prefs.in_app!==0;notifyEmailEnabled.checked=Boolean(prefs.email_enabled);notifySmsEnabled.checked=Boolean(prefs.sms_enabled);
}
document.getElementById('save-notifications')?.addEventListener('click',async()=>{
 const payload={email:notifyEmail.value,mobile:notifyMobile.value,in_app:notifyInapp.checked,email_enabled:notifyEmailEnabled.checked,sms_enabled:notifySmsEnabled.checked};
 if(!notifyEmail.reportValidity())return;
 try{const response=await erpFetch('/api/notification-settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});const data=await response.json();if(!response.ok)throw Error(data.error);toast(data.message);await refreshNotifications()}catch(error){toast(error.message,true)}
});
const languageSelect=document.getElementById('language'),density=document.getElementById('density'),fontSize=document.getElementById('font-size'),fontWeight=document.getElementById('font-weight'),confirmDelete=document.getElementById('confirm-delete');
function applyDisplayPreferences(){
  const size=localStorage.getItem('erpFontSize')||'medium',weight=localStorage.getItem('erpFontWeight')||'medium';
  document.body.classList.toggle('compact',(localStorage.getItem('erpDensity')||'comfortable')==='compact');
  document.body.dataset.fontSize=size;
  document.body.dataset.fontWeight=weight;
}
languageSelect.value=language;density.value=localStorage.getItem('erpDensity')||'comfortable';fontSize.value=localStorage.getItem('erpFontSize')||'medium';fontWeight.value=localStorage.getItem('erpFontWeight')||'medium';confirmDelete.checked=localStorage.getItem('erpConfirmDelete')!=='false';applyDisplayPreferences();
document.getElementById('save-settings').addEventListener('click',()=>{language=languageSelect.value;localStorage.setItem('erpLanguage',language);localStorage.setItem('erpDensity',density.value);localStorage.setItem('erpFontSize',fontSize.value);localStorage.setItem('erpFontWeight',fontWeight.value);localStorage.setItem('erpConfirmDelete',confirmDelete.checked);applyDisplayPreferences();applyLanguage();updateClock();toast('Settings saved.')});
window.addEventListener('click',e=>{if(e.target.classList.contains('modal'))closeModal(e.target.id)});
applyLanguage();
