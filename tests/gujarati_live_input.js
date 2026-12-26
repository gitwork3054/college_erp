const assert=require('node:assert/strict');
const engine=require('../static/gujarati-engine.js');
function type(raw,mode='phonetic'){
  let state={source:'',display:'',position:0};
  for(const letter of raw){
    const prev=state.display;
    const before={value:prev,start:prev.length,end:prev.length};
    const after=prev+letter;
    state=engine.resolveInput(state,before,after,after.length,'insertText',mode);
    assert.equal(state.source,raw.slice(0,state.source.length));
    assert.equal(state.position,state.display.length);
  }
  return state;
}
assert.equal(type('pani ni taklif').display,'પાણીની તકલીફ');
assert.equal(type('pankho chalu nathi').display,'પંખો ચાલુ નથી');
assert.equal(type('Water leakage','english').display,'પાણીનું લીકેજ');
assert.equal(type('Need 5 new chairs','english').display,'5 નવી ખુરશીઓ જોઈએ છે');
assert.equal(type('Fan is not working','english').display,'પંખો કામ કરતું નથી');
assert.equal(type('Please repair the projector.','english').display,'કૃપા કરીને પ્રોજેક્ટરની મરામત કરો.');
assert.equal(type('CMP-1001 water leakage','english').display,'CMP-1001 પાણીનું લીકેજ');
assert.equal(type('https://college.example/abc','english').display,'https://college.example/abc');
assert.equal(type('પાણીની તકલીફ').display,'પાણીની તકલીફ');
const state=type('pani');
const result=engine.resolveInput(state,{value:state.display,start:state.display.length,end:state.display.length},
  state.display.slice(0,-1),state.display.length-1,'deleteContentBackward','phonetic');
assert.equal(result.source,'pan');
assert.equal(result.display,engine.convert('pan'));
const replacement=engine.resolveInput(state,{value:state.display,start:0,end:state.display.length},'pankho',6,'insertFromPaste','phonetic');
assert.equal(replacement.display,'પંખો');
assert.equal(engine.convert(type('water leakage','english').display,'english'),'પાણીનું લીકેજ');
console.log('PASS live character-by-character input, English phrase conversion, paste, backspace, Gujarati and identifier preservation');
