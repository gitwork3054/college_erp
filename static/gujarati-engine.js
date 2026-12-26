/* Local input engine. Lexicon below is synchronized with gujarati.py. */
(function(root,factory){
  const engine=factory();
  if(typeof module==='object'&&module.exports)module.exports=engine;
  else root.erpGujaratiEngine=engine;
})(typeof globalThis==='object'?globalThis:this,function(){
  'use strict';
  const vocabulary = {"roman":{"pani ni":"પાણીની","paani ni":"પાણીની","pani nu":"પાણીનું","pani no":"પાણીનો","karvanu chhe":"કરવાનું છે","karvani jarur":"કરવાની જરૂર","nathi chaltu":"ચાલતું નથી","chalu nathi":"ચાલુ નથી","kaam nathi kartu":"કામ કરતું નથી","kam nathi kartu":"કામ કરતું નથી","kaam kartu nathi":"કામ કરતું નથી","kharab thai gayu":"ખરાબ થઈ ગયું","badalvu padse":"બદલવું પડશે","aavtu nathi":"આવતું નથી","tuteli chhe":"તૂટેલી છે","tuti gayu":"તૂટી ગયું","jaldi thi":"જલદીથી","saras rite":"સારી રીતે","pani":"પાણી","paani":"પાણી","ni":"ની","no":"નો","nu":"નું","na":"ના","ne":"ને","ma":"માં","maa":"માં","thi":"થી","mate":"માટે","maate":"માટે","ane":"અને","pan":"પણ","par":"પર","upar":"ઉપર","niche":"નીચે","andar":"અંદર","bahar":"બહાર","aa":"આ","a":"એ","te":"તે","eni":"એની","tenu":"તેનું","chhe":"છે","che":"છે","chhe nathi":"નથી","nathi":"નથી","hatu":"હતું","hati":"હતી","hata":"હતા","hase":"હશે","joie":"જોઈએ","joiye":"જોઈએ","joiae":"જોઈએ","jarur":"જરૂર","jaruri":"જરૂરી","taklif":"તકલીફ","takleef":"તકલીફ","samasya":"સમસ્યા","fariyad":"ફરિયાદ","fariyaad":"ફરિયાદ","farayad":"ફરિયાદ","mangani":"માંગણી","kaam":"કામ","kam":"કામ","kartu":"કરતું","kare":"કરે","karvu":"કરવું","karvanu":"કરવાનું","karvi":"કરવી","karavo":"કરાવો","karo":"કરો","thai":"થઈ","thay":"થાય","thayu":"થયું","gayu":"ગયું","gayi":"ગઈ","gaya":"ગયા","chaltu":"ચાલતું","chalto":"ચાલતો","chalti":"ચાલતી","chalu":"ચાલુ","bandh":"બંધ","kharab":"ખરાબ","tutelu":"તૂટેલું","tuteli":"તૂટેલી","tutyu":"તૂટ્યું","navu":"નવું","nava":"નવા","navi":"નવી","junu":"જૂનું","juna":"જૂના","juni":"જૂની","vadhu":"વધુ","ochhu":"ઓછું","jaldi":"જલદી","tatkalik":"તાત્કાલિક","aaje":"આજે","kaale":"કાલે","kale":"કાલે","samay":"સમય","vidhyarthi":"વિદ્યાર્થી","vidyarthi":"વિદ્યાર્થી","vibhag":"વિભાગ","kaksha":"કક્ષા","varg":"વર્ગ","khurshi":"ખુરશી","khursi":"ખુરશી","khurshio":"ખુરશીઓ","table":"ટેબલ","mej":"મેજ","pankho":"પંખો","pankha":"પંખા","bari":"બારી","darvajo":"દરવાજો","darwajo":"દરવાજો","nal":"નળ","pipe":"પાઇપ","light":"લાઇટ","vijli":"વીજળી","bijli":"વીજળી","khand":"ખંડ","oradu":"ઓરડો","orado":"ઓરડો","prayogshala":"પ્રયોગશાળા","safai":"સફાઈ","maramat":"મરામત","samarkam":"સમારકામ","badalvu":"બદલવું","lagadvu":"લગાડવું","lagadi":"લગાડી","tapas":"તપાસ","madad":"મદદ","mahiti":"માહિતી","vinanti":"વિનંતી","krupa":"કૃપા","krupaya":"કૃપા કરીને","mokalvu":"મોકલવું","mokalavo":"મોકલાવો","malyu":"મળ્યું","mali":"મળી","malel":"મળેલ","aavtu":"આવતું","aave":"આવે","aavyu":"આવ્યું","saras":"સરસ","barabar":"બરાબર","leak":"લીક","leakage":"લીકેજ","fan":"ફેન","computer":"કમ્પ્યુટર","projector":"પ્રોજેક્ટર","switch":"સ્વિચ","socket":"સોકેટ","wire":"વાયર","ac":"એસી","it":"આઈટી","pdf":"પીડીએફ","piu":"પીઆઈયુ","office":"ઓફિસ","college":"કોલેજ","classroom":"વર્ગખંડ","lab":"લેબ","laboratory":"પ્રયોગશાળા","maintenance":"જાળવણી","repair":"મરામત","equipment":"ઉપકરણ","stock":"સ્ટોક","inventory":"સામગ્રી"},"english":{"water leakage":"પાણીનું લીકેજ","water leaking":"પાણી લીક થાય છે","water supply":"પાણી પુરવઠો","water cooler":"વોટર કૂલર","drinking water":"પીવાનું પાણી","power cut":"વીજળી બંધ","power supply":"વીજ પુરવઠો","power failure":"વીજ પુરવઠો બંધ","electricity supply":"વીજ પુરવઠો","electrical wiring":"વીજ વાયરિંગ","loose wiring":"ઢીલું વાયરિંગ","short circuit":"શોર્ટ સર્કિટ","switch board":"સ્વિચબોર્ડ","air conditioner":"એર કન્ડિશનર","air conditioning":"એર કન્ડિશનિંગ","ceiling fan":"છતનો પંખો","computer lab":"કમ્પ્યુટર પ્રયોગશાળા","laboratory equipment":"પ્રયોગશાળાનાં ઉપકરણો","classroom furniture":"વર્ગખંડનું ફર્નિચર","college dean":"કોલેજના ડીન","dean office":"ડીન કચેરી","office supplies":"કાર્યાલયની સામગ્રી","office chair":"ઓફિસની ખુરશી","office chairs":"ઓફિસની ખુરશીઓ","first aid kit":"પ્રાથમિક સારવાર કિટ","fire extinguisher":"અગ્નિશામક સાધન","safety gloves":"સલામતીનાં મોજાં","urgent maintenance":"તાત્કાલિક જાળવણી","immediate attention":"તાત્કાલિક ધ્યાન","routine maintenance":"નિયમિત જાળવણી","repair work":"મરામત કાર્ય","maintenance work":"જાળવણી કાર્ય","civil work":"સિવિલ કામ","not working properly":"યોગ્ય રીતે કામ કરતું નથી","is not working":"કામ કરતું નથી","are not working":"કામ કરતા નથી","not working":"કામ કરતું નથી","not available":"ઉપલબ્ધ નથી","out of stock":"સ્ટોકમાં નથી","needs repair":"મરામત જરૂરી છે","need repair":"મરામત જરૂરી છે","repair required":"મરામત જરૂરી છે","needs replacement":"બદલવાની જરૂર છે","replacement required":"બદલવાની જરૂર છે","is damaged":"ક્ષતિગ્રસ્ત છે","is broken":"તૂટી ગયું છે","are broken":"તૂટી ગયા છે","has been completed":"પૂર્ણ થયું છે","is completed":"પૂર્ણ થયું છે","work completed":"કામ પૂર્ણ થયું છે","please check":"કૃપા કરીને તપાસો","please repair":"કૃપા કરીને મરામત કરો","as soon as possible":"શક્ય તેટલી વહેલી તકે","on priority":"પ્રાથમિકતાથી","requires immediate attention":"તાત્કાલિક ધ્યાન જરૂરી છે","new chairs":"નવી ખુરશીઓ","new chair":"નવી ખુરશી","new tables":"નવા ટેબલ","new table":"નવું ટેબલ","for students":"વિદ્યાર્થીઓ માટે","for practical sessions":"પ્રાયોગિક સત્રો માટે","for the laboratory":"પ્રયોગશાળા માટે","for the classroom":"વર્ગખંડ માટે","for classroom":"વર્ગખંડ માટે","for laboratory":"પ્રયોગશાળા માટે","please":"કૃપા કરીને","water":"પાણી","leakage":"લીકેજ","leak":"લીક","leaking":"લીક થાય છે","fan":"પંખો","fans":"પંખા","chair":"ખુરશી","chairs":"ખુરશીઓ","desk":"ડેસ્ક","desks":"ડેસ્ક","table":"ટેબલ","tables":"ટેબલ","door":"દરવાજો","doors":"દરવાજા","window":"બારી","windows":"બારીઓ","light":"લાઇટ","lights":"લાઇટો","switch":"સ્વિચ","switchboard":"સ્વિચબોર્ડ","socket":"સોકેટ","wire":"વાયર","wires":"વાયર","pipe":"પાઇપ","pipes":"પાઇપો","tap":"નળ","taps":"નળ","drain":"ગટર","floor":"ફર્શ","flooring":"ફ્લોરિંગ","wall":"દીવાલ","walls":"દીવાલો","ceiling":"છત","roof":"છત","computer":"કમ્પ્યુટર","computers":"કમ્પ્યુટરો","printer":"પ્રિન્ટર","projector":"પ્રોજેક્ટર","monitor":"મોનિટર","keyboard":"કીબોર્ડ","mouse":"માઉસ","network":"નેટવર્ક","internet":"ઇન્ટરનેટ","microscope":"માઇક્રોસ્કોપ","equipment":"ઉપકરણ","device":"ઉપકરણ","devices":"ઉપકરણો","laboratory":"પ્રયોગશાળા","lab":"પ્રયોગશાળા","classroom":"વર્ગખંડ","room":"ખંડ","hall":"હોલ","department":"વિભાગ","college":"કોલેજ","office":"કચેરી","hostel":"છાત્રાલય","library":"પુસ્તકાલય","anatomy":"શરીરરચના વિજ્ઞાન","physiology":"શરીરક્રિયા વિજ્ઞાન","biochemistry":"જીવરસાયણ વિજ્ઞાન","pathology":"રોગવિજ્ઞાન","microbiology":"સૂક્ષ્મજીવ વિજ્ઞાન","pharmacology":"ઔષધ વિજ્ઞાન","student":"વિદ્યાર્થી","students":"વિદ્યાર્થીઓ","staff":"કર્મચારીઓ","teacher":"શિક્ષક","dean":"ડીન","maintenance":"જાળવણી","repair":"મરામત","replace":"બદલો","replacement":"બદલી","install":"સ્થાપિત કરો","installation":"સ્થાપન","cleaning":"સફાઈ","clean":"સાફ કરો","check":"તપાસો","inspection":"તપાસ","service":"સેવા","servicing":"સર્વિસિંગ","calibration":"કેલિબ્રેશન","damage":"નુકસાન","damaged":"ક્ષતિગ્રસ્ત","broken":"તૂટેલું","loose":"ઢીલું","urgent":"તાત્કાલિક","immediate":"તાત્કાલિક","high":"ઉચ્ચ","required":"જરૂરી છે","needed":"જોઈએ છે","necessary":"જરૂરી","need":"જોઈએ છે","request":"માંગણી","complaint":"ફરિયાદ","issue":"સમસ્યા","problem":"સમસ્યા","resolved":"ઉકેલાયું","completed":"પૂર્ણ","approved":"મંજૂર","pending":"બાકી","rejected":"નકાર્યું","new":"નવું","old":"જૂનું","more":"વધુ","quantity":"જથ્થો","stock":"સ્ટોક","items":"વસ્તુઓ","item":"વસ્તુ","purchase":"ખરીદી","budget":"બજેટ","quotation":"ભાવપત્રક","vendor":"વિક્રેતા","document":"દસ્તાવેજ","report":"અહેવાલ","today":"આજે","tomorrow":"આવતીકાલે","yesterday":"ગઈકાલે","morning":"સવારે","evening":"સાંજે","in":"માં","at":"માં","for":"માટે","from":"થી","to":"માટે","with":"સાથે","and":"અને","or":"અથવા","of":"નું","is":"છે","are":"છે","was":"હતું","were":"હતા","the":"","a":"","an":"","this":"આ","that":"તે"},"vowels":{"aa":["આ","ા"],"ee":["ઈ","ી"],"ii":["ઈ","ી"],"oo":["ઊ","ૂ"],"uu":["ઊ","ૂ"],"ai":["ઐ","ૈ"],"au":["ઔ","ૌ"],"a":["અ",""],"i":["ઇ","િ"],"u":["ઉ","ુ"],"e":["એ","ે"],"o":["ઓ","ો"]},"consonants":{"chh":"છ","ksh":"ક્ષ","kh":"ખ","gh":"ઘ","ch":"ચ","jh":"ઝ","th":"થ","dh":"ધ","ph":"ફ","bh":"ભ","sh":"શ","tr":"ત્ર","gn":"જ્ઞ","ng":"ં","ny":"ઞ","k":"ક","g":"ગ","c":"ક","j":"જ","t":"ત","d":"દ","n":"ન","p":"પ","b":"બ","m":"મ","y":"ય","r":"ર","l":"લ","v":"વ","w":"વ","s":"સ","h":"હ","f":"ફ","z":"ઝ","q":"ક","x":"ક્સ","T":"ટ","D":"ડ","N":"ણ"},"protectedPattern":"https?://[^\\s]+|\\b[\\w.+-]+@[\\w.-]+\\.[A-Za-z]{2,}\\b|\\b[A-Z][A-Z0-9]*[-/]\\d+[A-Z0-9/-]*\\b|\\b\\d+[A-Za-z]+\\d*\\b"};
  const {roman:ROMAN,english:ENGLISH,vowels:VOWELS,consonants:CONSONANTS}=vocabulary;
  const tokens=[...new Set([...Object.keys(VOWELS),...Object.keys(CONSONANTS)])].sort((a,b)=>b.length-a.length);
  const letters={A:'એ',B:'બી',C:'સી',D:'ડી',E:'ઈ',F:'એફ',G:'જી',H:'એચ',I:'આઈ',J:'જે',K:'કે',L:'એલ',M:'એમ',N:'એન',O:'ઓ',P:'પી',Q:'ક્યૂ',R:'આર',S:'એસ',T:'ટી',U:'યુ',V:'વી',W:'ડબલ્યુ',X:'એક્સ',Y:'વાય',Z:'ઝેડ'};
  const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
  function phonetic(word){
    if(own(ROMAN,word.toLowerCase()))return ROMAN[word.toLowerCase()];
    if(/^[A-Z]+$/.test(word)&&word.length>1)return [...word].map(c=>letters[c]).join('');
    word=[...word].map(c=>'TDN'.includes(c)?c:c.toLowerCase()).join('');
    let result='',pending=false,pos=0;
    while(pos<word.length){
      const token=tokens.find(t=>word.startsWith(t,pos))||word[pos];pos+=token.length;
      if(own(VOWELS,token)){result+=VOWELS[token][pending?1:0];pending=false;}
      else if(own(CONSONANTS,token)){if(pending)result+='્';result+=CONSONANTS[token];pending=true;}
      else{result+=token;pending=false;}
    }
    return result;
  }
  function glossaryPattern(dict){
    return new RegExp('(?<![A-Za-z])(?:'+Object.keys(dict).sort((a,b)=>b.length-a.length)
      .map(s=>s.split(' ').join('\\s+')).join('|')+')(?![A-Za-z])','gi');
  }
  const romanPattern=glossaryPattern(ROMAN),englishPattern=glossaryPattern(ENGLISH);
  const normalizedKey=s=>s.toLowerCase().trim().replace(/\s+/g,' ');
  const roman=s=>s.replace(romanPattern,m=>ROMAN[normalizedKey(m)]).replace(/[A-Za-z]+/g,phonetic);
  function english(s){
    const terms=x=>roman(x.replace(englishPattern,m=>ENGLISH[normalizedKey(m)]).trim());
    let m=s.match(/^\s*(?:we\s+)?(?:need|require|want)\s+(.+?)([.!?]?)\s*$/i);
    if(m)return terms(m[1])+' જોઈએ છે'+m[2];
    m=s.match(/^\s*(please\s+)?(repair|replace|check|clean)\s+(.+?)([.!?]?)\s*$/i);
    if(m){const endings={repair:'ની મરામત કરો',replace:' બદલો',check:' તપાસો',clean:' સાફ કરો'};return (m[1]?'કૃપા કરીને ':'')+terms(m[3])+endings[m[2].toLowerCase()]+m[4];}
    m=s.match(/^\s*(.+?)\s+(?:is\s+|are\s+)?(?:required|needed)\s*([.!?]?)$/i);
    if(m)return terms(m[1])+' જરૂરી છે'+m[2];
    m=s.match(/^\s*(.+?)\s+(?:in|at)\s+(.+?)([.!?]?)\s*$/i);
    if(m)return terms(m[2])+'માં '+terms(m[1])+m[3];
    m=s.match(/^\s*(.+?)\s+for\s+(.+?)([.!?]?)\s*$/i);
    if(m)return terms(m[2])+' માટે '+terms(m[1])+m[3];
    return terms(s).replace(/ {2,}/g,' ');
  }
  // Use ASCII email/local-part boundaries, matching identifiers and URLs as opaque text.
  const protectedPattern=/(?:https?:\/\/[^\s]+|\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b|\b[A-Z][A-Z0-9]*[-/]\d+[A-Z0-9/-]*\b|\b\d+[A-Za-z]+\d*\b)/gi;
  function convert(text,mode='phonetic'){
    if(typeof text!=='string'||!/[A-Za-z]/.test(text))return text;
    function transform(s){
      if(!s.trim())return s;
      if(mode!=='english')return roman(s);
      return s.split(/(\r\n|\r|\n)/).map(line=>{
        if(!line.trim())return line;
        return line.match(/^\s*/)[0]+english(line.trim())+line.match(/\s*$/)[0];
      }).join('');
    }
    let result='',pos=0;
    for(const match of text.matchAll(protectedPattern)){result+=transform(text.slice(pos,match.index))+match[0];pos=match.index+match[0].length;}
    return (result+transform(text.slice(pos))).normalize('NFC');
  }
  // Track raw keystrokes separately from the displayed Gujarati so a whole word or
  // English phrase can be reinterpreted as the user finishes typing it.
  function resolveInput(previous,before,after,caret,inputType,mode){
    let source=after, end=caret===after.length;
    if(previous&&before&&before.value===previous.display&&before.start===before.end&&before.end===before.value.length&&end){
      if(inputType.startsWith('insert')&&after.startsWith(before.value)){
        source=previous.source+after.slice(before.value.length);
      }else if(inputType==='deleteContentBackward'&&previous.source!==previous.display&&/[A-Za-z0-9\s.,!?]$/.test(previous.source)){
        source=Array.from(previous.source).slice(0,-1).join('');
      }
    }
    const display=convert(source,mode);
    const position=end?display.length:Math.min(convert(after.slice(0,caret),mode).length,display.length);
    return {source,display,position};
  }
  return {convert,resolveInput};
});
