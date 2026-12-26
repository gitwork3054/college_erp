"""Local Gujarati input conversion for college records.

Phonetic input supports everyday Roman Gujarati and a deterministic phonetic fallback.
English mode uses a college-domain bilingual phrase glossary, then phonetically renders
unrecognized words. It is intentionally not represented as general machine translation.
No record content is transmitted to external translation services.
"""
import re
import unicodedata

ROMAN = {
    "pani ni":"પાણીની","paani ni":"પાણીની","pani nu":"પાણીનું","pani no":"પાણીનો",
    "karvanu chhe":"કરવાનું છે","karvani jarur":"કરવાની જરૂર","nathi chaltu":"ચાલતું નથી",
    "chalu nathi":"ચાલુ નથી","kaam nathi kartu":"કામ કરતું નથી","kam nathi kartu":"કામ કરતું નથી",
    "kaam kartu nathi":"કામ કરતું નથી","kharab thai gayu":"ખરાબ થઈ ગયું",
    "badalvu padse":"બદલવું પડશે","aavtu nathi":"આવતું નથી","tuteli chhe":"તૂટેલી છે",
    "tuti gayu":"તૂટી ગયું","jaldi thi":"જલદીથી","saras rite":"સારી રીતે",
    "pani":"પાણી","paani":"પાણી","ni":"ની","no":"નો","nu":"નું","na":"ના","ne":"ને","ma":"માં","maa":"માં",
    "thi":"થી","mate":"માટે","maate":"માટે","ane":"અને","pan":"પણ","par":"પર","upar":"ઉપર",
    "niche":"નીચે","andar":"અંદર","bahar":"બહાર","aa":"આ","a":"એ","te":"તે","eni":"એની","tenu":"તેનું",
    "chhe":"છે","che":"છે","chhe nathi":"નથી","nathi":"નથી","hatu":"હતું","hati":"હતી","hata":"હતા","hase":"હશે",
    "joie":"જોઈએ","joiye":"જોઈએ","joiae":"જોઈએ","jarur":"જરૂર","jaruri":"જરૂરી","taklif":"તકલીફ","takleef":"તકલીફ",
    "samasya":"સમસ્યા","fariyad":"ફરિયાદ","fariyaad":"ફરિયાદ","farayad":"ફરિયાદ","mangani":"માંગણી",
    "kaam":"કામ","kam":"કામ","kartu":"કરતું","kare":"કરે","karvu":"કરવું","karvanu":"કરવાનું",
    "karvi":"કરવી","karavo":"કરાવો","karo":"કરો","thai":"થઈ","thay":"થાય","thayu":"થયું","gayu":"ગયું",
    "gayi":"ગઈ","gaya":"ગયા","chaltu":"ચાલતું","chalto":"ચાલતો","chalti":"ચાલતી","chalu":"ચાલુ",
    "bandh":"બંધ","kharab":"ખરાબ","tutelu":"તૂટેલું","tuteli":"તૂટેલી","tutyu":"તૂટ્યું","navu":"નવું",
    "nava":"નવા","navi":"નવી","junu":"જૂનું","juna":"જૂના","juni":"જૂની","vadhu":"વધુ","ochhu":"ઓછું",
    "jaldi":"જલદી","tatkalik":"તાત્કાલિક","aaje":"આજે","kaale":"કાલે","kale":"કાલે","samay":"સમય",
    "vidhyarthi":"વિદ્યાર્થી","vidyarthi":"વિદ્યાર્થી","vibhag":"વિભાગ","kaksha":"કક્ષા","varg":"વર્ગ",
    "khurshi":"ખુરશી","khursi":"ખુરશી","khurshio":"ખુરશીઓ","table":"ટેબલ","mej":"મેજ","pankho":"પંખો","pankha":"પંખા",
    "bari":"બારી","darvajo":"દરવાજો","darwajo":"દરવાજો","nal":"નળ","pipe":"પાઇપ","light":"લાઇટ",
    "vijli":"વીજળી","bijli":"વીજળી","khand":"ખંડ","oradu":"ઓરડો","orado":"ઓરડો","prayogshala":"પ્રયોગશાળા",
    "safai":"સફાઈ","maramat":"મરામત","samarkam":"સમારકામ","badalvu":"બદલવું","lagadvu":"લગાડવું",
    "lagadi":"લગાડી","tapas":"તપાસ","madad":"મદદ","mahiti":"માહિતી","vinanti":"વિનંતી","krupa":"કૃપા",
    "krupaya":"કૃપા કરીને","mokalvu":"મોકલવું","mokalavo":"મોકલાવો","malyu":"મળ્યું","mali":"મળી",
    "malel":"મળેલ","aavtu":"આવતું","aave":"આવે","aavyu":"આવ્યું","saras":"સરસ","barabar":"બરાબર",
    "leak":"લીક","leakage":"લીકેજ","fan":"ફેન","computer":"કમ્પ્યુટર","projector":"પ્રોજેક્ટર",
    "switch":"સ્વિચ","socket":"સોકેટ","wire":"વાયર","ac":"એસી","it":"આઈટી","pdf":"પીડીએફ","piu":"પીઆઈયુ",
    "office":"ઓફિસ","college":"કોલેજ","classroom":"વર્ગખંડ","lab":"લેબ","laboratory":"પ્રયોગશાળા",
    "maintenance":"જાળવણી","repair":"મરામત","equipment":"ઉપકરણ","stock":"સ્ટોક","inventory":"સામગ્રી",
}

ENGLISH = {
    "water leakage":"પાણીનું લીકેજ","water leaking":"પાણી લીક થાય છે","water supply":"પાણી પુરવઠો",
    "water cooler":"વોટર કૂલર","drinking water":"પીવાનું પાણી","power cut":"વીજળી બંધ","power supply":"વીજ પુરવઠો",
    "power failure":"વીજ પુરવઠો બંધ","electricity supply":"વીજ પુરવઠો","electrical wiring":"વીજ વાયરિંગ",
    "loose wiring":"ઢીલું વાયરિંગ","short circuit":"શોર્ટ સર્કિટ","switch board":"સ્વિચબોર્ડ",
    "air conditioner":"એર કન્ડિશનર","air conditioning":"એર કન્ડિશનિંગ","ceiling fan":"છતનો પંખો",
    "computer lab":"કમ્પ્યુટર પ્રયોગશાળા","laboratory equipment":"પ્રયોગશાળાનાં ઉપકરણો",
    "classroom furniture":"વર્ગખંડનું ફર્નિચર","college dean":"કોલેજના ડીન","dean office":"ડીન કચેરી",
    "office supplies":"કાર્યાલયની સામગ્રી","office chair":"ઓફિસની ખુરશી","office chairs":"ઓફિસની ખુરશીઓ",
    "first aid kit":"પ્રાથમિક સારવાર કિટ","fire extinguisher":"અગ્નિશામક સાધન","safety gloves":"સલામતીનાં મોજાં",
    "urgent maintenance":"તાત્કાલિક જાળવણી","immediate attention":"તાત્કાલિક ધ્યાન","routine maintenance":"નિયમિત જાળવણી",
    "repair work":"મરામત કાર્ય","maintenance work":"જાળવણી કાર્ય","civil work":"સિવિલ કામ",
    "not working properly":"યોગ્ય રીતે કામ કરતું નથી","is not working":"કામ કરતું નથી","are not working":"કામ કરતા નથી",
    "not working":"કામ કરતું નથી","not available":"ઉપલબ્ધ નથી","out of stock":"સ્ટોકમાં નથી",
    "needs repair":"મરામત જરૂરી છે","need repair":"મરામત જરૂરી છે","repair required":"મરામત જરૂરી છે",
    "needs replacement":"બદલવાની જરૂર છે","replacement required":"બદલવાની જરૂર છે",
    "is damaged":"ક્ષતિગ્રસ્ત છે","is broken":"તૂટી ગયું છે","are broken":"તૂટી ગયા છે",
    "has been completed":"પૂર્ણ થયું છે","is completed":"પૂર્ણ થયું છે","work completed":"કામ પૂર્ણ થયું છે",
    "please check":"કૃપા કરીને તપાસો","please repair":"કૃપા કરીને મરામત કરો",
    "as soon as possible":"શક્ય તેટલી વહેલી તકે","on priority":"પ્રાથમિકતાથી","requires immediate attention":"તાત્કાલિક ધ્યાન જરૂરી છે",
    "new chairs":"નવી ખુરશીઓ","new chair":"નવી ખુરશી","new tables":"નવા ટેબલ","new table":"નવું ટેબલ",
    "for students":"વિદ્યાર્થીઓ માટે","for practical sessions":"પ્રાયોગિક સત્રો માટે","for the laboratory":"પ્રયોગશાળા માટે",
    "for the classroom":"વર્ગખંડ માટે","for classroom":"વર્ગખંડ માટે","for laboratory":"પ્રયોગશાળા માટે",
    "please":"કૃપા કરીને","water":"પાણી","leakage":"લીકેજ","leak":"લીક","leaking":"લીક થાય છે",
    "fan":"પંખો","fans":"પંખા","chair":"ખુરશી","chairs":"ખુરશીઓ","desk":"ડેસ્ક","desks":"ડેસ્ક",
    "table":"ટેબલ","tables":"ટેબલ","door":"દરવાજો","doors":"દરવાજા","window":"બારી","windows":"બારીઓ",
    "light":"લાઇટ","lights":"લાઇટો","switch":"સ્વિચ","switchboard":"સ્વિચબોર્ડ","socket":"સોકેટ",
    "wire":"વાયર","wires":"વાયર","pipe":"પાઇપ","pipes":"પાઇપો","tap":"નળ","taps":"નળ","drain":"ગટર",
    "floor":"ફર્શ","flooring":"ફ્લોરિંગ","wall":"દીવાલ","walls":"દીવાલો","ceiling":"છત","roof":"છત",
    "computer":"કમ્પ્યુટર","computers":"કમ્પ્યુટરો","printer":"પ્રિન્ટર","projector":"પ્રોજેક્ટર",
    "monitor":"મોનિટર","keyboard":"કીબોર્ડ","mouse":"માઉસ","network":"નેટવર્ક","internet":"ઇન્ટરનેટ",
    "microscope":"માઇક્રોસ્કોપ","equipment":"ઉપકરણ","device":"ઉપકરણ","devices":"ઉપકરણો",
    "laboratory":"પ્રયોગશાળા","lab":"પ્રયોગશાળા","classroom":"વર્ગખંડ","room":"ખંડ","hall":"હોલ",
    "department":"વિભાગ","college":"કોલેજ","office":"કચેરી","hostel":"છાત્રાલય","library":"પુસ્તકાલય",
    "anatomy":"શરીરરચના વિજ્ઞાન","physiology":"શરીરક્રિયા વિજ્ઞાન","biochemistry":"જીવરસાયણ વિજ્ઞાન",
    "pathology":"રોગવિજ્ઞાન","microbiology":"સૂક્ષ્મજીવ વિજ્ઞાન","pharmacology":"ઔષધ વિજ્ઞાન",
    "student":"વિદ્યાર્થી","students":"વિદ્યાર્થીઓ","staff":"કર્મચારીઓ","teacher":"શિક્ષક","dean":"ડીન",
    "maintenance":"જાળવણી","repair":"મરામત","replace":"બદલો","replacement":"બદલી","install":"સ્થાપિત કરો",
    "installation":"સ્થાપન","cleaning":"સફાઈ","clean":"સાફ કરો","check":"તપાસો","inspection":"તપાસ",
    "service":"સેવા","servicing":"સર્વિસિંગ","calibration":"કેલિબ્રેશન","damage":"નુકસાન","damaged":"ક્ષતિગ્રસ્ત",
    "broken":"તૂટેલું","loose":"ઢીલું","urgent":"તાત્કાલિક","immediate":"તાત્કાલિક","high":"ઉચ્ચ",
    "required":"જરૂરી છે","needed":"જોઈએ છે","necessary":"જરૂરી","need":"જોઈએ છે","request":"માંગણી",
    "complaint":"ફરિયાદ","issue":"સમસ્યા","problem":"સમસ્યા","resolved":"ઉકેલાયું","completed":"પૂર્ણ",
    "approved":"મંજૂર","pending":"બાકી","rejected":"નકાર્યું","new":"નવું","old":"જૂનું",
    "more":"વધુ","quantity":"જથ્થો","stock":"સ્ટોક","items":"વસ્તુઓ","item":"વસ્તુ","purchase":"ખરીદી",
    "budget":"બજેટ","quotation":"ભાવપત્રક","vendor":"વિક્રેતા","document":"દસ્તાવેજ","report":"અહેવાલ",
    "today":"આજે","tomorrow":"આવતીકાલે","yesterday":"ગઈકાલે","morning":"સવારે","evening":"સાંજે",
    "in":"માં","at":"માં","for":"માટે","from":"થી","to":"માટે","with":"સાથે","and":"અને","or":"અથવા",
    "of":"નું","is":"છે","are":"છે","was":"હતું","were":"હતા","the":"","a":"","an":"","this":"આ","that":"તે",
}

VOWELS = {"aa":("આ","ા"),"ee":("ઈ","ી"),"ii":("ઈ","ી"),"oo":("ઊ","ૂ"),"uu":("ઊ","ૂ"),
          "ai":("ઐ","ૈ"),"au":("ઔ","ૌ"),"a":("અ",""),"i":("ઇ","િ"),"u":("ઉ","ુ"),
          "e":("એ","ે"),"o":("ઓ","ો")}
CONSONANTS = {"chh":"છ","ksh":"ક્ષ","kh":"ખ","gh":"ઘ","ch":"ચ","jh":"ઝ","th":"થ","dh":"ધ","ph":"ફ",
              "bh":"ભ","sh":"શ","tr":"ત્ર","gn":"જ્ઞ","ng":"ં","ny":"ઞ","k":"ક","g":"ગ","c":"ક","j":"જ",
              "t":"ત","d":"દ","n":"ન","p":"પ","b":"બ","m":"મ","y":"ય","r":"ર","l":"લ","v":"વ","w":"વ",
              "s":"સ","h":"હ","f":"ફ","z":"ઝ","q":"ક","x":"ક્સ","T":"ટ","D":"ડ","N":"ણ"}
# Longest tokens first, with ordinary ASCII words and punctuation handled separately.
TOKENS = sorted(set(VOWELS)|set(CONSONANTS), key=len, reverse=True)
PROTECTED = re.compile(r"https?://[^\s]+|\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b|\b[A-Z][A-Z0-9]*[-/]\d+[A-Z0-9/-]*\b|\b\d+[A-Za-z]+\d*\b", re.I)
ASCII = re.compile(r"[A-Za-z]+")
def phonetic(word):
    if word.casefold() in ROMAN:
        return ROMAN[word.casefold()]
    if word.isupper() and len(word)>1:
        letters={"A":"એ","B":"બી","C":"સી","D":"ડી","E":"ઈ","F":"એફ","G":"જી","H":"એચ","I":"આઈ","J":"જે","K":"કે","L":"એલ","M":"એમ","N":"એન","O":"ઓ","P":"પી","Q":"ક્યૂ","R":"આર","S":"એસ","T":"ટી","U":"યુ","V":"વી","W":"ડબલ્યુ","X":"એક્સ","Y":"વાય","Z":"ઝેડ"}
        return "".join(letters[c] for c in word)
    word = word[0].lower()+word[1:] if word[:1].isupper() and word[0] not in "TDN" else word
    word = "".join(c if c in "TDN" else c.lower() for c in word)
    out=[]; pending=False; pos=0
    while pos<len(word):
        token=next((t for t in TOKENS if word.startswith(t,pos)),word[pos])
        pos+=len(token)
        if token in VOWELS:
            standalone,mark=VOWELS[token]
            out.append(mark if pending else standalone);pending=False
        elif token in CONSONANTS:
            if pending:out.append("્")
            out.append(CONSONANTS[token]);pending=True
        else:
            out.append(token);pending=False
    return "".join(out)

def compile_glossary(glossary):
    return re.compile(r"(?<![A-Za-z])(?:"+"|".join(re.escape(s).replace(r"\ ",r"\s+") for s in sorted(glossary,key=len,reverse=True))+r")(?![A-Za-z])",re.I)

ROMAN_RE = compile_glossary(ROMAN)
ENGLISH_RE = compile_glossary(ENGLISH)

def roman(text):
    text=ROMAN_RE.sub(lambda m:ROMAN[" ".join(m.group().lower().split())],text)
    return ASCII.sub(lambda m:phonetic(m.group()),text)

def english(text):
    # A few high-frequency grammatical constructions reorder into natural Gujarati.
    def terms(value):
        return roman(ENGLISH_RE.sub(lambda m:ENGLISH[" ".join(m.group().lower().split())],value).strip())
    m=re.fullmatch(r"\s*(?:we\s+)?(?:need|require|want)\s+(.+?)([.!?]?)\s*",text,re.I)
    if m:return terms(m[1])+" જોઈએ છે"+m[2]
    m=re.fullmatch(r"\s*(?:please\s+)?(?:repair|replace|check|clean)\s+(.+?)([.!?]?)\s*",text,re.I)
    if m:
        action=re.search(r"\b(repair|replace|check|clean)\b",text,re.I).group().lower()
        endings={"repair":"ની મરામત કરો","replace":" બદલો","check":" તપાસો","clean":" સાફ કરો"}
        return ("કૃપા કરીને " if text.strip().lower().startswith("please") else "")+terms(m[1])+endings[action]+m[2]
    m=re.fullmatch(r"\s*(.+?)\s+(?:is\s+|are\s+)?(?:required|needed)\s*([.!?]?)",text,re.I)
    if m:return terms(m[1])+" જરૂરી છે"+m[2]
    m=re.fullmatch(r"\s*(.+?)\s+(?:in|at)\s+(.+?)([.!?]?)\s*",text,re.I)
    if m:return terms(m[2])+"માં "+terms(m[1])+m[3]
    m=re.fullmatch(r"\s*(.+?)\s+for\s+(.+?)([.!?]?)\s*",text,re.I)
    if m:return terms(m[2])+" માટે "+terms(m[1])+m[3]
    return re.sub(r" {2,}"," ",terms(text))

def convert(text, mode="phonetic"):
    """Convert only ordinary Latin words, preserving Gujarati, numbers and identifiers."""
    if not isinstance(text,str) or not ASCII.search(text):return text
    def transform(segment):
        if not segment or not segment.strip():return segment
        if mode!="english":return roman(segment)
        def line_convert(line):
            if not line.strip():return line
            lead=line[:len(line)-len(line.lstrip())]
            tail=line[len(line.rstrip()):]
            return lead+english(line.strip())+tail
        return "".join(line_convert(line) for line in segment.splitlines(keepends=True))
    parts=[]; position=0
    for match in PROTECTED.finditer(text):
        parts.append(transform(text[position:match.start()]))
        parts.append(match.group());position=match.end()
    parts.append(transform(text[position:]))
    return unicodedata.normalize("NFC","".join(parts))

# Explicit record fields only: never convert IDs, dates, status/routing, account names,
# passwords, PINs, attachment metadata, recipient identities or financial quantities.
RECORD_FIELDS = {
    "create_complaint": {"subject","description"},
    "create_inventory": {"item","reason"},
    "create_pio_report": {"title","details"},
    "update_record": {"subject","description","item","reason","title","details","remarks"},
    "college_draft": {"subject","description","item","reason","title","details"},
    "college_condemnations": {"item","description"},
    "advanced.create_operation": {"title","location","unit","notes"},
    "advanced.update_asset": {"title","location"},
    "advanced.raise_asset_issue": {"subject","description"},
    "advanced.maintenance_create": {"title"},
    "advanced.maintenance_complete": {"notes"},
    "advanced.stock_movement": {"reason"},
    "advanced.purchase_quote": {"vendor","notes"},
    "advanced.change_work": {"note","notes","reason"},
    "advanced.post_comment": {"body"},
}
