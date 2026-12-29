/* Run with node tests/os-regression.cjs; no dependencies. */
const fs=require('node:fs'),assert=require('node:assert/strict'),vm=require('node:vm');
const html=fs.readFileSync('index.html','utf8'),script=html.match(/<script>([\s\S]*?)<\/script>/)[1];
function extract(name,next){const a=script.indexOf(name),b=script.indexOf(next,a);assert(a>=0&&b>a);return script.slice(a,b);}
const sandbox={localDateStr:()=> '2026-12-28',autoAddDays:()=> '2027-01-04',safeExternalUrl:s=>/^https?:\/\//.test(s||'')?s:'',db:{osMission:null}};
vm.createContext(sandbox);
vm.runInContext(extract('function sweepFreq(item)','function autoFreqLabel')+extract('function autoPrefillUrl(url)','function autoProfileCopyButtons')+'\n'+extract('const osNum=','function osRender()')+'\nthis.f={sweepFreq,autoPrefillUrl,osNetEstimate,osQuadrant,osRank,osGoal};',sandbox);
const f=sandbox.f;
assert.equal(f.sweepFreq({category:'Sweepstakes'}),'one');
assert.equal(f.sweepFreq({category:'Daily-entry sweepstakes'}),'daily');
assert.equal(f.autoPrefillUrl('https://example.org/?email={email}'),'');
assert.equal(f.autoPrefillUrl('https://example.org/offer'),'https://example.org/offer');
const o={cash:100,merch:0,prob:70,cost:0,url:'https://example.org',category:'Recovery',status:'pending',deadline:'2027-01-02'};
assert.equal(f.osNetEstimate(o),70);
assert.equal(f.osQuadrant(o),'urgent');
assert.equal(f.osQuadrant({...o,deadline:'2027-02-01'}),'cultivate');
assert.equal(f.osQuadrant({...o,deadline:'2026-12-27'}),'eliminate');
assert.equal(f.osQuadrant({...o,cost:5}),'eliminate');
assert.equal(f.osQuadrant({...o,url:''}),'eliminate');
assert.equal(f.osQuadrant({...o,prob:0}),'delegate');
assert.equal(f.osQuadrant({...o,category:'Sweepstakes'}),'delegate');
assert.equal(f.osGoal(),null);
sandbox.db.osMission={name:'Utilities',target:250,start:'2026-12-28'};
assert.equal(f.osGoal().target,250);
assert(html.includes('osRulesConfirmed'));
assert(script.includes("if(!$('osRulesConfirmed')?.checked)"));
assert(html.includes('data-bottom-tab="queue"'));
assert(html.includes("localStorage.getItem('fve-v1')"));
console.log('Passed 17 WINNER OS regression assertions');
