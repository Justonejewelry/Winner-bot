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
assert(script.includes("!review.ready||!$('osRulesConfirmed')?.checked"));
assert(html.includes('data-bottom-tab="queue"'));
assert(html.includes("localStorage.getItem('fve-v1')"));
console.log('Passed 17 WINNER OS regression assertions');
const vs={db:{opportunities:[],wins:[],victoria:null},localDateStr:()=> '2026-12-29',autoAddDays:(s,n)=>{const d=new Date(s+'T12:00:00Z');d.setUTCDate(d.getUTCDate()+n);return d.toISOString().slice(0,10)},safeExternalUrl:s=>/^https?:\/\//.test(s||'')?s:'',profileMatch:()=>({delta:0,reasons:[]}),osNetEstimate:o=>(Number(o.cash)||0)*(Number(o.prob)||0)/100-(Number(o.cost)||0),osNum:n=>Number(n)||0};
vm.createContext(vs);vm.runInContext(extract('const V_CATEGORIES=', 'function vPersist(')+'\nthis.f={vDate,vClean,vBlockers,vStatus,vOutcomes,vPriority,vDecisions};',vs);
const v=vs.f;
assert.equal(v.vDate('2026-02-30'),false);
assert.equal(v.vDate('2028-02-29'),true);
const lead={id:'one',title:'Test',status:'pending',category:'Recovery',url:'https://example.org',cost:0,cash:100,prob:50,time:20,deadline:'2027-02-01'};
assert.equal(v.vBlockers(lead).length,0);
assert.equal(v.vBlockers({...lead,cost:1}).length,1);
assert.equal(v.vBlockers({...lead,cost:''}).length,1);
assert.equal(v.vBlockers({...lead,url:'javascript:alert(0)',deadline:'2026-12-28'}).length,2);
assert.equal(v.vBlockers({...lead,category:'Sweepstakes'}).length,1);
const recovery={id:'rec',title:'Test',category:'Recovery',submitted:'2026-12-20',follow:'2026-12-29',expected:123,closed:false};
assert.equal(v.vStatus(recovery),'due');
assert.equal(v.vStatus({...recovery,follow:'2026-12-30'}),'waiting');
assert.equal(v.vStatus({...recovery,closed:true}),'closed');
const receipt={recoveryId:'rec',cash:80,merch:20,spent:4};
assert.equal(v.vStatus(recovery,'2026-12-29',[receipt]),'received');
assert.equal(v.vOutcomes([recovery],[receipt])[0].net,96);
assert.equal(v.vOutcomes([recovery],[]).length,0);
assert.equal(v.vOutcomes([{...recovery,closed:true}],[])[0].closed,1);
assert.equal(v.vClean({cases:[recovery,recovery,{...recovery,id:'bad',follow:'invalid'}]}).cases.length,1);
assert.equal(v.vClean({cases:[{...recovery,url:'javascript:alert(1)'}]}).cases[0].url,'');
assert.equal(v.vPriority(lead,'2026-12-29',[{category:'Recovery',received:1,closed:0}]).learning,0);
assert.equal(v.vPriority(lead,'2026-12-29',[{category:'Recovery',received:2,closed:0}]).learning,8);
vs.db.opportunities=[lead,{...lead,id:'late',deadline:'2026-12-30'},{...lead,id:'fee',cost:1}];
vs.db.victoria={cases:[],snoozes:[{id:'one',until:'2026-12-30'},{id:'late',until:'2026-12-30'}]};
assert.equal(v.vDecisions().later[0].o.id,'one');
assert.equal(v.vDecisions().ready[0].o.id,'late');
assert.equal(v.vDecisions().check[0].o.id,'fee');
console.log('Passed 21 Chica outcome and safety assertions');

{
const ps={vText:(x,n=200)=>typeof x==='string'?x.trim().slice(0,n):'',V_CATEGORIES:['Recovery','Other'],vDate:vs.f.vDate,vAmount:n=>Number.isFinite(Number(n))&&Number(n)>=0?Number(n):0,vStatus:vs.f.vStatus,vLinkedWin:(c,w)=>w.find(x=>x.recoveryId===c.id),autoAddDays:vs.autoAddDays};
vm.createContext(ps);
vm.runInContext(extract('const P_BUDGETS=','function pCandidates(')+'\nthis.f={pTask,pClean,pRecovery,pPlan,pWeekly};',ps);
const p=ps.f,today='2026-12-29',t1=p.pTask({kind:'follow',ref:'one',title:'Follow up',category:'Recovery',minutes:10}),t2=p.pTask({kind:'review',ref:'two',title:'Review',category:'Other',minutes:5});
assert.equal(p.pTask({kind:'invalid',ref:'x',title:'bad'}),null);
assert.equal(p.pClean(null).budget,30);
assert.equal(p.pClean({budget:45}).budget,45);
assert.equal(p.pClean({budget:999}).budget,30);
assert.equal(p.pTask({kind:'review',ref:'x',title:'Work',minutes:0}).minutes,5);
let plan=p.pPlan([t1,t2],[],10,today);
assert.equal(plan.planned.length,1);
assert.equal(plan.planned[0].key,t1.key);
assert.equal(plan.overflow[0].key,t2.key);
assert.equal(plan.allocated,10);
const log={...t1,actual:6,day:today,id:'log1'};
plan=p.pPlan([t1,t2],[log],10,today);
assert.equal(plan.spent,6);
assert.equal(plan.remaining,4);
assert.equal(plan.planned.length,0);
assert.equal(plan.overflow.length,1);
assert.equal(p.pPlan([t2,t2],[],20,today).planned.length,1);
assert.equal(p.pPlan([t2],[{...log,day:'2026-12-28'}],10,today).spent,0);
assert.equal(p.pPlan([t2],[{...log,actual:15}],10,today).remaining,0);
assert.equal(p.pClean({logs:[log,log,{...log,id:'bad',actual:-2}]}).logs.length,1);
assert.equal(p.pClean({active:{...t1,day:today,startedAt:1}}).active.key,t1.key);
const case1={id:'one',oppId:'opp',title:'Follow up',category:'Recovery',submitted:'2026-12-22',follow:'2026-12-28',expected:120,closed:false};
const case2={...case1,id:'two',follow:today,expected:15};
const receipt={recoveryId:'one',cash:75,merch:0,spent:5,date:today};
const rec=p.pRecovery([case1,case2],[],today);
assert.equal(rec.overdue.length,1);
assert.equal(rec.due.length,2);
assert.equal(rec.potential,120);
assert.equal(p.pRecovery([case1],[receipt],today).overdue.length,0);
let week=p.pWeekly([log],[receipt],[case1],today);
assert.equal(week.minutes,6);
assert.equal(week.net,70);
assert.equal(week.measured,1);
assert.equal(week.rows[0].perHour,700);
assert.equal(p.pWeekly([], [receipt], [case1],today).measured,0);
const pursuit={...p.pTask({kind:'pursue',ref:'opp',title:'Pursue',category:'Recovery',minutes:15}),actual:10,day:today,id:'p1'};
assert.equal(p.pWeekly([pursuit],[receipt],[case1],today).measured,1);
assert.equal(p.pWeekly([pursuit],[receipt],[case1,{...case2,oppId:'opp'}],today).measured,0);
console.log('Passed 29 Chica Autopilot planning and accounting assertions');
}

{
const cs={URL, vText:(x,n=200)=>typeof x==='string'?x.trim().slice(0,n):'',V_CATEGORIES:['Recovery','Other'],vDate:vs.f.vDate,vStatus:vs.f.vStatus};
vm.createContext(cs);
vm.runInContext(extract('const C_IMAGE_MAX=','function cEntries(')+'\nthis.f={cUrl,cExtractUrl,cCaptureClean,cClean,cRankSearch,cAlertSet,cImageValid};',cs);
const c=cs.f;
assert.equal(c.cUrl('javascript:alert(1)'),'');
assert.equal(c.cUrl('https://name:secret@example.org/'),'');
assert.equal(c.cUrl('https://example.org/offer'),'https://example.org/offer');
assert.equal(c.cExtractUrl('Open https://example.org/refund. Thanks'),'https://example.org/refund');
assert.equal(c.cExtractUrl('nothing here'),'');
assert.equal(c.cImageValid('data:image/svg+xml;base64,abcd'),false);
assert.equal(c.cImageValid('data:image/jpeg;base64,abcd'),true);
assert.equal(c.cImageValid('data:image/jpeg;base64,'+'a'.repeat(180000)),false);
const cap={id:'cap-x',title:'Refund lead',notes:'Veteran refund',url:'https://example.org/refund',category:'Recovery',day:'2026-12-29'};
assert.equal(c.cCaptureClean({...cap,image:'data:image/svg+xml;base64,abcd'}).image,'');
assert.equal(c.cCaptureClean({id:'empty',title:'Empty'}),null);
assert.equal(c.cClean({captures:[cap,cap]}).captures.length,1);
assert.equal(c.cClean({read:['a','a',5]}).read.length,1);
const entries=[{kind:'capture',title:'Refund lead',detail:'Saved',keywords:'Veteran refund'},{kind:'discovery',title:'Another offer',detail:'public',keywords:'veteran refund'},{kind:'opp',title:'Refund',detail:'veteran'}];
assert.equal(c.cRankSearch(entries,'veteran refund').length,3);
assert.equal(c.cRankSearch(entries,'refund','capture')[0].kind,'capture');
assert.equal(c.cRankSearch(entries,'veteran refund','saved').length,1);
assert.equal(c.cRankSearch(entries,'unknown').length,0);
assert.equal(c.cRankSearch(entries,'').length,0);
const today='2026-12-29',case1={id:'r',title:'Follow up',follow:'2026-12-28',closed:false},deadline={id:'o',title:'Deadline',status:'candidate',deadline:'2026-12-30'};
const args={today,soon:'2027-01-01',cases:[case1],opportunities:[deadline],wins:[],captures:[cap],generatedAt:'scan',changes:2,fresh:true,active:null,pending:0};
const alerts=c.cAlertSet(args);
assert.equal(alerts[0].kind,'follow');
assert.equal(alerts[1].kind,'opp');
assert.equal(alerts[2].kind,'captures');
assert.equal(alerts[3].kind,'discover');
assert.equal(c.cAlertSet({...args,wins:[{recoveryId:'r'}]}).some(x=>x.kind==='follow'),false);
assert.equal(c.cAlertSet({...args,captures:[{...cap,oppId:'o'}]}).some(x=>x.kind==='captures'),false);
assert.equal(c.cAlertSet({...args,fresh:false}).some(x=>x.id==='stale:'+today),true);
assert.equal(c.cAlertSet({...args,opportunities:[{...deadline,deadline:'2026-12-28'}]}).some(x=>x.kind==='opp'),false);
console.log('Passed 25 command center capture, search and alert assertions');
}

{
const ns={URL,db:{nationState:'CA'}};
vm.createContext(ns);vm.runInContext(extract('const N_STATES=','const seed=')+'\nthis.n={N_STATES,nRegion,nGeo,nMatches,nRecommendation,nShield,nCategory,nGeoLabel};',ns);
const n=ns.n;
assert.equal(Object.keys(n.N_STATES).length,56);
assert.equal(n.nRegion('CA'),'CA');
assert.equal(n.nRegion('XX'),'');
assert.equal(n.nRegion({}),'');
assert.equal(n.nMatches({geography:'state',states:['NY']},'CA'),false);
assert.equal(n.nMatches({geography:'state',states:['CA']},'CA'),true);
assert.equal(n.nMatches({geography:'unknown'},'CA'),true);
assert.equal(n.nMatches({geography:'unknown'},'national'),false);
assert.equal(n.nMatches({geography:'nationwide'},'national'),true);
assert.equal(n.nMatches({title:'Texas Unclaimed Property Search'},'NY'),false);
assert.equal(n.nRecommendation({geography:'state',states:['CA']}),true);
ns.db.nationState='';assert.equal(n.nRecommendation({geography:'state',states:['CA']}),false);
assert.equal(n.nShield({url:'https://www.ftc.gov/enforcement/refunds'}).length,0);
assert.equal(n.nShield({url:'https://name:secret@example.org'}).length,1);
assert.equal(n.nShield({url:'https://bit.ly/example'}).length,1);
assert.equal(n.nShield({url:'https://example.org',title:'Advance fee required'}).length,1);
assert.equal(n.nCategory({purpose:'Recovery'}),'Recovery');
console.log('Passed 17 nationwide region and Scam Shield assertions');
}

assert(html.includes('CHICA AUTOPILOT'));
assert(html.includes('CHICA / MORNING BRIEFING'));
assert(html.includes('aria-label="Chica action desk"'));
assert(!html.includes('VICTORIA /'));
assert(script.includes('db.victoria'));
assert(script.includes('window.WinnerChica'));
assert(html.includes('<h1>Chica <span>Ching</span></h1>'));
assert(script.includes("localStorage.getItem('fve-v1')"));
assert(script.includes('winner-vault-v1'));
assert(script.includes('winnerbot.contact.v1'));
console.log('Passed Chica rebrand and persistence compatibility assertions');

{
const rs={URL,nRegion:x=>['CA','NY','national'].includes(x)?x:'',nItemStates:x=>x.states||[],nMatches:(x,s)=>s==='national'?x.geography==='nationwide':!s||x.geography!=='state'||(x.states||[]).includes(s),nGeoLabel:x=>x.geography||'unknown',normalizeUrl:x=>x,cUrl:x=>/^https?:\/\//.test(x||'')?x:'',intelOfficial:x=>String(x.verification||'').startsWith('Official'),parseDiscoveryDate:x=>x||'',vDate:vs.f.vDate};
vm.createContext(rs);vm.runInContext(extract('const R_TYPES=','let rSelected=')+'\nthis.r={rRule,rClean,rToken,rResults,rMatches,rMark,rAlertRows};',rs);const r=rs.r,today='2026-12-29';
const watch=r.rRule({id:'test',name:'Money in CA',type:'recovery',region:'CA',query:'refund',official:true});
const lead={id:'a',title:'Example refund notice',category:'Refund / recovery notice',purpose:'Recovery',url:'https://example.org/refund',verification:'Official notice',geography:'state',states:['CA'],closeDate:'2027-01-10',dateState:'open'};
assert(watch);assert.equal(watch.active,true);
assert.equal(r.rRule({...watch,query:'',type:'all'}),null);
assert.equal(r.rClean({watches:[watch,watch]}).watches.length,1);
assert.equal(r.rClean({watches:Array.from({length:15},(_,i)=>({...watch,id:'w'+i}))}).watches.length,12);
assert.equal(r.rMatches(lead,watch,today),true);
assert.equal(r.rMatches({...lead,states:['NY']},watch,today),false);
assert.equal(r.rMatches({...lead,geography:'unknown'},watch,today),true);
assert.equal(r.rMatches({...lead,eligibility:'organization'},watch,today),false);
assert.equal(r.rMatches({...lead,eligibility:'organization'},{...watch,includeOrg:true},today),true);
assert.equal(r.rMatches({...lead,verification:'Third-party'},watch,today),false);
assert.equal(r.rMatches({...lead,url:'javascript:alert(1)'},watch,today),false);
assert.equal(r.rMatches({...lead,closeDate:'2026-12-28'},watch,today),false);
assert.equal(r.rMatches({...lead,closeDate:'2027-02-30'},watch,today),false);
assert.equal(r.rMatches({...lead,title:'Other notice',category:'Other',purpose:'Benefits'},watch,today),false);
const token=r.rToken(lead),read=r.rMark(watch,[token]);
assert.equal(r.rToken({...lead,lastSeenAt:'2027-01-11',changeStatus:'new'}),token);
assert.notEqual(r.rToken({...lead,summary:'Changed terms'}),token);
assert.equal(r.rResults(watch,[lead,lead],today).total,1);
assert.equal(r.rResults(read,[lead],today).unread,0);
assert.equal(r.rResults(read,[{...lead,summary:'Changed terms'}],today).unread,1);
const row=r.rResults(watch,[lead],today);
assert.equal(r.rAlertRows({rows:[row]}).length,1);
assert.equal(r.rAlertRows({rows:[{...row,watch:{...watch,active:false}}]}).length,0);
assert.equal(r.rAlertRows({rows:[r.rResults(read,[lead],today)]}).length,0);
assert.equal(r.rAlertRows({rows:[row]})[0].id,r.rAlertRows({rows:[row]})[0].id);
console.log('Passed 23 Chica Money Radar watch, deduplication and alert assertions');
}

{
const ms={URL,esc:s=>String(s).replace(/&/g,'&amp;').replace(/"/g,'&quot;').replace(/</g,'&lt;')};
vm.createContext(ms);
vm.runInContext(extract('function normalizeUrl','function isDuplicateOpportunity')+extract('const M_APPROVED_PHOTOS=','function renderSamples')+'\nthis.m={merchandisePhoto,samplePhoto};',ms);
const m=ms.m, sprite={title:'FREE 20oz Sprite',url:'https://www.freeflys.com/free-samples/free-20oz-sprite/'},kong={title:'FREE KONG Toy for Dogs or Cats',url:'https://www.freeflys.com/free-stuff-freebies/free-kong-toy-for-dogs-or-cats/'},neilmed={title:'FREE NeilMed Sinus Rinse Kit or NasaFlo Neti Pot',url:'https://www.freeflys.com/free-samples/free-neilmed-sinus-rinse-bottle-kit/'};
assert.equal(m.merchandisePhoto(sprite).asset,'assets/sprite-20oz.png');
assert.equal(m.merchandisePhoto({...sprite,url:sprite.url+'?utm_source=example'}).license,'CC BY-SA 4.0');
assert.equal(m.merchandisePhoto({...sprite,title:'FREE Sprite Zero'}),null);
assert.equal(m.merchandisePhoto({...sprite,url:'https://example.org/wrong'}),null);
assert.equal(m.merchandisePhoto(neilmed).asset,'assets/neilmed-sinus-rinse.jpg');
assert(m.samplePhoto(neilmed).includes('OathOn'));
assert(m.samplePhoto(neilmed).includes('one listed product option'));
assert(m.samplePhoto(sprite).includes('Famartin'));
assert.equal(m.merchandisePhoto(kong).asset,'assets/kong-classic.jpg');
assert(m.samplePhoto(kong).includes('Hawkins'));
assert.equal(m.merchandisePhoto({...kong,title:'FREE KONG Cat Toy'}),null);
assert.equal(m.samplePhoto({title:'FREE Dove Cream Mask Sample'}),'');
assert.equal(m.samplePhoto({title:'FREE protein bar'}),'');
assert.equal(m.samplePhoto({title:'FREE software download'}),'');
assert(!html.includes('sample-photo-atlas.png'));
assert(!html.includes('sample-art-'));
assert(!html.includes('photo-hero sample-hero'));
assert(html.includes('assets/sweepstakes-hero.png'));
for(const file of ['assets/sprite-20oz.png','assets/neilmed-sinus-rinse.jpg','assets/kong-classic.jpg','assets/sweepstakes-hero.png'])assert(fs.statSync(file).size>1000);
console.log('Passed exact product photo matching, credits, and no placeholder artwork assertions');
}

{
const ks={URL,N_STATES:{CA:'California',NY:'New York'},nRegion:x=>['CA','NY','national'].includes(x)?x:'',nItemStates:x=>x.states||[],nGeo:x=>x.geography||'unknown',nMatches:(x,s)=>s==='national'?x.geography==='nationwide':!s||x.geography!=='state'||(x.states||[]).includes(s),nShield:x=>x.url.startsWith('https://')?[]:['unsafe'],normalizeUrl:x=>x,cUrl:x=>/^https?:\/\//.test(x||'')?x:'',intelOfficial:x=>String(x.verification||'').startsWith('Official'),parseDiscoveryDate:x=>x||'',vDate:vs.f.vDate,vText:(x,n=200)=>typeof x==='string'?x.trim().slice(0,n):''};
vm.createContext(ks);vm.runInContext(extract('function rHash','function rTypeMatch')+extract('const K_LANES=','function kCandidates')+'\nthis.k={kLane,kCandidate,kClean,kSuggest,kCheck};',ks);
const k=ks.k,today='2026-12-29',a={title:'Unclaimed property search',category:'Recovery',purpose:'Recovery',url:'https://example.org/property',verification:'Official directory',geography:'nationwide',dateState:'none',qualityScore:80},b={...a,title:'Workers Owed Wages',url:'https://example.org/wages'},c={...a,title:'Refunds and settlements',url:'https://example.org/refund'},state={...a,geography:'state',states:['CA']};
assert.equal(k.kLane(a),'property');
assert.equal(k.kLane(b),'wages');
assert.equal(k.kLane(c),'refund');
assert.equal(k.kCandidate({...a,cost:1},'public','',today),null);
assert.equal(k.kCandidate({...a,eligibility:'organization'},'public','',today),null);
assert.equal(k.kCandidate({...a,closeDate:'2026-12-28'},'public','',today),null);
assert.equal(k.kCandidate({...a,title:'Credit card signup bonus'},'public','',today),null);
assert.equal(k.kCandidate(state,'public','',today),null);
assert.equal(k.kCandidate(state,'public','NY',today),null);
assert(k.kCandidate(state,'public','CA',today));
const source=[a,a,b,c].map(x=>k.kCandidate(x,'public','',today)),rows=k.kSuggest(source,'recover');
assert.equal(rows.length,3);
assert.equal(new Set(rows.map(x=>x.key)).size,3);
assert.equal(new Set(rows.map(x=>x.lane)).size,3);
let plan=k.kClean({goal:'recover',region:'',rows:rows.map(x=>({...x,checked:true})),review:true});
assert.equal(plan.rows.length,3);
assert.equal(k.kCheck(plan,source,'').ready,true);
assert.equal(k.kCheck(plan,source,'CA').ready,false);
assert.equal(k.kCheck(plan,source.slice(0,2),'').ready,false);
assert.equal(k.kCheck(plan,[...source.slice(0,3),k.kCandidate({...c,summary:'changed'},'public','',today)],'').ready,false);
assert.equal(k.kClean({goal:'recover',rows:[{...rows[0],url:'javascript:alert(1)'}]}),null);
assert.equal(k.kClean({goal:'recover',rows:[rows[0],rows[0]],review:true}).review,false);
console.log('Passed Opportunity Stack distinct-source, zero-cost, geography, review and changed-record assertions');
}

{
const ds={URL,localDateStr:()=> '2026-12-29',parseDiscoveryDate:x=>x||'',safeExternalUrl:x=>/^https:\/\//.test(x||'')?x:'',esc:x=>String(x),discoveryData:{items:[]}};
vm.createContext(ds);
vm.runInContext(extract('function normalizeUrl','function isDuplicateOpportunity')+extract('function sweepIs','function renderSweepstakes')+'\nthis.d={sweepEntryUrl,sweepInfo,sweepFields,sweepActions};',ds);
const d=ds.d,listing='https://www.infinitesweeps.com/sweepstake/319911-Test.html',entry='https://www.sweeppromo.com/fbsweeps/sweeps/Example',rules='https://www.sweeppromo.com/fbsweeps/pages/Example/rules';
const lead={title:'Campaign',category:'Sweepstakes',url:listing,entryUrl:entry,rulesUrl:rules,entryLinkStatus:'sponsor-located',closeDate:'2026-12-31'};
assert.equal(d.sweepInfo(lead).entry,entry);
assert.equal(d.sweepInfo(lead).listing,listing);
assert.equal(d.sweepInfo(lead).rules,rules);
assert.equal(d.sweepInfo(lead,[],'2027-01-01').entry,'');
assert.equal(d.sweepInfo({...lead,entryLinkStatus:''}).entry,'');
assert.equal(d.sweepInfo({...lead,entryUrl:'https://infinitesweeps.com/click/?SID=123'}).entry,'');
assert.equal(d.sweepEntryUrl('https://bit.ly/example'),'');
assert.equal(d.sweepEntryUrl('https://user:pass@example.com/entry'),'');
assert.equal(d.sweepEntryUrl('https://127.0.0.1/entry'),'');
assert.equal(d.sweepInfo({kind:'sweep',title:'Campaign',url:listing},[lead]).entry,entry);
assert.equal(d.sweepInfo({...lead,kind:'sweep'},[{...lead,entryUrl:''}]).entry,'');
assert.equal(d.sweepInfo({title:'Personal entry',category:'Sweepstakes',status:'candidate',url:'https://example.com/enter',rulesUrl:'https://example.com/rules'}).rules,'https://example.com/rules');
assert(d.sweepActions(lead).includes('Open sponsor entry page'));
assert(d.sweepActions({...lead,entryUrl:''}).includes('Direct entry not located'));
assert.equal(d.sweepFields(lead).listingUrl,listing);
const manual={...lead,entryUrl:entry,entryLinkStatus:'rules-located',entryMethod:'manual-email'};
assert.equal(d.sweepInfo(manual).entry,'');
assert(d.sweepInfo(manual).rulesOnly);
assert.equal(d.sweepFields(manual).entryMethod,'manual-email');
assert(d.sweepActions(manual).includes('manual email entry'));
assert(!d.sweepActions(manual).includes('sweep-enter'));
assert(!d.sweepInfo({...manual,rulesUrl:'https://bit.ly/fake'}).rulesOnly);
assert(html.includes('Direct entry links only'));
console.log('Passed direct sweepstakes destination, fallback and saved record assertions');
}

/* WB-01 / WB-02 / WB-03: deterministic source-health and review fixtures. */
{
const hs={URL,localDateStr:()=> '2026-12-29',safeExternalUrl:s=>/^https?:\/\//.test(s||'')?s:'',vDate:vs.f.vDate,parseDiscoveryDate:s=>s||'',nStateFits:()=>true,profileMatch:()=>({mismatch:false})};
vm.createContext(hs);
vm.runInContext(extract('function retainedSourceRows','function renderIntel')+extract('function normalizeUrl','function isDuplicateOpportunity')+extract('function reviewSourceUrl','function autoReviewGate')+extract('function sampleReviewCandidates','function todaySampleReviews')+'\nthis.h={discoveryHealth,healthText,scanWarningDetails,sampleReviewCandidates,retainedSourceRows};',hs);
const h=hs.h;
const good=Array.from({length:9},(_,i)=>({name:'Feed '+i,status:'ok'}));
const rows=[...good,{name:'Empty RSS',status:'empty'},{name:'Partial API',status:'partial'},{name:'Directory',status:'directory'}];
const data={errors:[],intelligence:{schemaVersion:1,summary:{sourcesChecked:11,sourcesHealthy:9,sourcesWithWarnings:2},sourceHealth:rows}};
let health=h.discoveryHealth(data);
assert.equal(health.checked,11);assert.equal(health.healthy,9);assert.equal(health.warnings,2);assert.equal(health.directory,1);
assert.equal(h.healthText(health),'9/11 responded without warnings · 2 source warnings · 0 transport errors');
assert(h.scanWarningDetails(health).includes('Empty RSS (empty / unparsed feed)'));
assert(h.scanWarningDetails(health).includes('Partial API (partial response)'));
assert(!h.scanWarningDetails(health).includes('Directory'));
health=h.discoveryHealth({...data,errors:['Network failure']});
assert.equal(health.warnings,2);
assert(h.healthText(health).includes('1 transport error'));
assert(h.scanWarningDetails(health).includes('Transport errors: Network failure'));
assert(h.healthText(h.discoveryHealth({errors:[]})).includes('Source health unavailable'));
assert(h.healthText(h.discoveryHealth({})).includes('transport error count unavailable'));
assert.equal(h.discoveryHealth({intelligence:{schemaVersion:1,summary:data.intelligence.summary}}).warnings,2);
assert.equal(h.discoveryHealth({intelligence:{schemaVersion:1,sourceHealth:rows}}).checked,11);
assert.equal(h.discoveryHealth({intelligence:{schemaVersion:1,summary:{sourcesChecked:1,sourcesHealthy:1,sourcesWithWarnings:1}}}).warnings,null);
assert.equal(h.discoveryHealth({errors:[],intelligence:{schemaVersion:1,summary:{sourcesChecked:0,sourcesHealthy:0,sourcesWithWarnings:0},sourceHealth:[{name:'Directory',status:'directory'}]}}).checked,0);
const stamp=new Date().toISOString();
const stale={title:'Old sample',url:'https://example.org/old',source:'Empty RSS',status:'stale-reference',lastSeenAt:stamp};
const old={...stale,url:'https://example.org/outdated',lastSeenAt:'2000-01-01T00:00:00Z'};
const paused={name:'Retired feed',status:'paused',reason:'Replaced'};
const augmented={...data,intelligence:{...data.intelligence,sourceHealth:[...rows,paused],retainedLeads:[stale,old,{...stale,url:'javascript:alert(1)'}]}};
assert.equal(h.discoveryHealth(augmented).checked,11);
assert.equal(h.discoveryHealth(augmented).paused,1);
assert.equal(h.discoveryHealth(augmented).retained,1);
assert(h.healthText(h.discoveryHealth(augmented)).includes('1 paused source · 1 stale reference'));
assert(h.scanWarningDetails(h.discoveryHealth(augmented)).includes('Paused (not counted as healthy)'));
assert.equal(h.retainedSourceRows({...augmented,items:[stale]}).length,0);

const lead={id:'x',title:'Example sample',url:'https://sample.example.test/offer',category:'Free sample',cost:'unknown',status:'New'};
const checked={...lead,id:'b',url:'https://sample.example.test/second',status:'Reviewed'};
const samples=[lead,{...lead,id:'dupe',url:lead.url+'?utm_source=feed'},checked,{...lead,id:'fee',url:'https://example.org/fee',cost:'fee'},{...lead,id:'expired',url:'https://example.org/expired',deadline:'2026-12-28'},{...lead,id:'invalid',url:'https://example.org/invalid',deadline:'2026-02-30'},{...lead,id:'directory',url:'https://example.org/dir',category:'Testing directory'},{...lead,id:'requested',url:'https://example.org/requested',status:'Requested'},{...lead,id:'unsafe',url:'javascript:alert(1)'}];
assert.equal(h.sampleReviewCandidates(samples,'2026-12-29').map(x=>x.id).join(','),'x,b');
assert.equal(h.sampleReviewCandidates(samples,'2026-12-29',new Set([lead.url])).map(x=>x.id).join(','),'b');
assert.equal(h.sampleReviewCandidates([], '2026-12-29').length,0);
const production=JSON.parse(fs.readFileSync('data/discoveries.json','utf8'));
const prodHealth=h.discoveryHealth(production);
assert.equal(prodHealth.checked,prodHealth.healthy+prodHealth.warnings);
console.log('Passed source-health model, legacy/transport fallback, review deduplication and current index reconciliation assertions');
}
{
const ss={URL,localDateStr:()=> '2026-12-29',parseDiscoveryDate:x=>x||'',safeExternalUrl:x=>/^https:\/\//.test(x||'')?x:'',esc:x=>String(x),discoveryData:{items:[]}};
vm.createContext(ss);
vm.runInContext(extract('function normalizeUrl','function isDuplicateOpportunity')+extract('function sweepIs','function renderSweepstakes')+'\nthis.count=sweepInventory;',ss);
const lead={title:'Campaign',category:'Sweepstakes',url:'https://www.infinitesweeps.com/sweepstake/999-test.html',entryUrl:'https://example.org/entry',entryLinkStatus:'sponsor-located'};
const count=ss.count([lead,{...lead,entryUrl:''},{...lead,status:'directory'},{...lead,closeDate:'2026-12-28'},{...lead,entryUrl:'',entryLinkStatus:'rules-located',rulesUrl:'https://example.org/rules',entryMethod:'manual-email'}]);
assert.equal(count.total,5);assert.equal(count.rulesOnly,1);assert.equal(count.direct,1);assert.equal(count.unresolved,1);assert.equal(count.directory,1);assert.equal(count.expired,1);
assert.equal(count.total,count.direct+count.rulesOnly+count.unresolved+count.directory+count.expired);
console.log('Passed exhaustive sweepstakes inventory assertions');
}

{
const gateSandbox={URL,localDateStr:()=> '2026-12-29',parseDiscoveryDate:x=>x||'',safeExternalUrl:x=>/^https:\/\//.test(x||'')?x:'',esc:x=>String(x),nState:()=> 'TX',nStateFits:x=>x.geography!=='state'||x.states.includes('TX'),profileMatch:x=>({mismatch:!!x.mismatch}),discoveryData:{items:[]},db:{sampleRequests:[]}};
vm.createContext(gateSandbox);
vm.runInContext(extract('function normalizeUrl','function isDuplicateOpportunity')+extract('function sweepIs','function renderSweepstakes')+extract('function autoKey','function isAutoEnrolled')+extract('function sweepFreq(item)','function autoFreqLabel')+extract('function reviewSourceUrl','function autoEligibleSweeps')+extract('function retainedSourceRows','function discoveryHealth')+'\nthis.g={reviewKnownBlock,reviewTermsUrl,autoReviewGate,autoReviewReady,autoKey,sampleOfferInfo,sampleOfferBlock};',gateSandbox);
const g=gateSandbox.g;
const source={kind:'sample',id:'test',title:'Sample fixture',url:'https://www.freeflys.com/offer/abc',category:'Free sample',status:'New',cost:'unknown'};
const enrolled={...source,key:g.autoKey('sample',source.url,source.id),frequency:'one'};
gateSandbox.db.sampleRequests=[source];
let gate=g.autoReviewGate(enrolled);
assert.equal(gate.block,'');
assert(!g.autoReviewReady(gate,'',[true,true,true]));
assert(!g.autoReviewReady(gate,source.url,[true,true,true]));
assert(!g.autoReviewReady(gate,'https://brand.example.org/terms',[true,false,true]));
assert(g.autoReviewReady(gate,'https://brand.example.org/terms',[true,true,true]));
const signature=gate.signature;
for(const update of [{cost:'fee'},{requiredCost:2},{cost:'5'},{requiredCost:'2.50'},{shippingCost:'$4.99'},{requiredCost:'FEE'},{shippingCost:'USD 3.25'},{status:'Closed'},{deadline:'2026-12-28'},{url:'javascript:alert(1)'},{geography:'state',states:['CA']},{mismatch:true}]){
 const row={...source,...update};
 assert(g.reviewKnownBlock(row,'2026-12-29'),JSON.stringify(update));
}
for(const cost of [0,'0','0.00','$0.00','unknown','free','',null,undefined]){
 assert.equal(g.reviewKnownBlock({...source,cost},'2026-12-29'),'',String(cost));
}
// Extended formats and malformed data must never bypass the guided-review gate.
for(const field of ['cost','requiredCost','shippingCost']){
 for(const value of ['5 USD','.50','5.','1,000','+5',' USD 12.50 ','$5 shipping','fee: $5','5 dollars',true,false,[],{amount:5},-1,'-1',NaN,Infinity,'1e2']){
  assert(g.reviewKnownBlock({...source,[field]:value},'2026-12-29'),field+': '+String(value));
 }
 for(const value of [0,'0','0.00','0 USD','USD 0.00','+0','$.00','unknown','free','  ','',null,undefined]){
  assert.equal(g.reviewKnownBlock({...source,[field]:value},'2026-12-29'),'',field+': '+String(value));
 }
}
assert.equal(g.reviewKnownBlock({...source,requiredCost:true},'2026-12-29'),'Recorded cost format is unrecognized. Recheck the source before guided review.');
for(const fee of [{requiredCost:'5 USD'},{shippingCost:'$5 shipping'},{cost:{amount:5}},{requiredCost:true}]){
 Object.assign(source,fee);
 assert(!g.autoReviewReady(g.autoReviewGate(enrolled),'https://brand.example.org/terms',[true,true,true]),JSON.stringify(fee));
 for(const field of Object.keys(fee))delete source[field];
 source.cost='unknown';
}
for(const fee of [{requiredCost:'1.25'},{shippingCost:'$3.99'},{cost:'5.00'}]){
 Object.assign(source,fee);
 assert(!g.autoReviewReady(g.autoReviewGate(enrolled),'https://brand.example.org/terms',[true,true,true]),JSON.stringify(fee));
 for(const field of Object.keys(fee))delete source[field];
 source.cost='unknown';
}
source.shippingCost='unknown';const withShipping=g.autoReviewGate(enrolled).signature;
source.shippingCost='0';assert.notEqual(g.autoReviewGate(enrolled).signature,withShipping);
delete source.shippingCost;
assert(!g.reviewTermsUrl('https://bit.ly/example'));
assert(!g.reviewTermsUrl('http://brand.example.org/offer'));
source.notes='Shipping terms updated';assert.notEqual(g.autoReviewGate(enrolled).signature,signature);
source.cost='fee';assert(!g.autoReviewReady(g.autoReviewGate(enrolled),'https://brand.example.org/terms',[true,true,true]));
source.cost='unknown';
const direct={...source,sampleRoute:'direct',sampleCheckedOn:'2026-12-29',sampleOfferUrl:'https://brand.example.org/request',sampleEvidenceUrl:'https://brand.example.org/terms',sampleEvidenceType:'official',sampleCostEvidence:'free-item'};
gateSandbox.discoveryData.items=[direct];
assert.equal(g.autoReviewGate(enrolled).entry,'https://brand.example.org/request');
assert.equal(g.autoReviewGate(enrolled).rules,'https://brand.example.org/terms');
assert.equal(g.sampleOfferInfo(source).cost,'free-item');
for(const route of ['manual','program','unavailable','stale']){
 gateSandbox.discoveryData.items=[{...direct,sampleRoute:route}];
 assert(g.autoReviewGate(enrolled).block,route);
 assert(!g.autoReviewReady(g.autoReviewGate(enrolled),'https://brand.example.org/terms',[true,true,true]));
}
gateSandbox.discoveryData.items=[{...direct,title:'Different product'}];assert.equal(g.sampleOfferInfo(source).route,'stale');
gateSandbox.discoveryData.items=[{...direct,sampleCheckedOn:'2026-12-01'}];assert.equal(g.sampleOfferInfo(source).route,'stale');
gateSandbox.discoveryData.items=[{...direct,sampleOfferDeadline:'2026-12-28'}];assert.equal(g.sampleOfferInfo(source).route,'unavailable');
gateSandbox.discoveryData.items=[{...direct,sampleOfferUrl:'https://www.freeflys.com/fake'}];assert.equal(g.sampleOfferInfo(source).route,'unresolved');
gateSandbox.discoveryData.items=[];
gateSandbox.discoveryData.intelligence={retainedLeads:[{title:source.title,url:source.url,source:'Failed feed',status:'stale-reference',lastSeenAt:new Date().toISOString()}]};
assert(g.autoReviewGate(enrolled).block.includes('Source did not return'));
assert(!g.autoReviewReady(g.autoReviewGate(enrolled),'https://brand.example.org/terms',[true,true,true]));
delete gateSandbox.discoveryData.intelligence;
const sweep={kind:'sweep',title:'Sweep fixture',url:'https://www.infinitesweeps.com/sweepstake/example.html',category:'Sweepstakes',entryLinkStatus:'sponsor-located',entryUrl:'https://example.org/campaign',rulesUrl:'https://example.org/rules',frequency:'daily'};
sweep.key=g.autoKey('sweep',sweep.url,'sw');
gate=g.autoReviewGate(sweep);assert(!gate.block);assert.equal(gate.rules,'https://example.org/rules');
gateSandbox.discoveryData.items=[{...sweep,entryUrl:'',rulesUrl:''}];assert(g.autoReviewGate(sweep).block.includes('not located'));
gateSandbox.discoveryData.items=[{...sweep,entryUrl:'',entryLinkStatus:'rules-located',entryMethod:'manual-email'}];assert(g.autoReviewGate(sweep).block.includes('Official method only'));
gateSandbox.discoveryData.items=[{...sweep,entryFrequency:'weekly'}];assert.equal(g.autoReviewGate(sweep).frequency,'weekly');
assert.notEqual(g.autoReviewGate(sweep).signature,gate.signature);
console.log('Passed review-only cost, official terms, mismatch, missing destination, changed terms and frequency fixtures');
}

{
const sandbox={URL,localDateStr:()=> '2026-12-29',parseDiscoveryDate:x=>x||'',safeExternalUrl:x=>/^https:\/\//.test(x||'')?x:'',esc:x=>String(x),discoveryData:{items:[]}};
vm.createContext(sandbox);
vm.runInContext(extract('function normalizeUrl','function isDuplicateOpportunity')+extract('function sweepIs','function renderSweepstakes')+extract('function testingProgramRows','function renderTestingPrograms')+'\nthis.rows=testingProgramRows;',sandbox);
const program={title:'Official Tester',url:'https://example.org/testing',sourceUrl:'https://example.org/testing',category:'Free sample / product testing directory',status:'directory',source:'Tester (official program)',verification:'Official program page; availability and selection are not guaranteed'};
const rows=sandbox.rows([program,{...program},{...program,url:'https://bit.ly/fake',sourceUrl:'https://bit.ly/fake'},{...program,verification:'Unverified'},{...program,status:'listed'},{...program,sourceUrl:'https://other.example.org/testing'}]);
assert.equal(rows.length,1);assert.equal(rows[0].url,program.url);
console.log('Passed official testing-directory provenance, deduplication and safe URL checks');
}

{
 const today='2026-12-29',date=(s,n)=>{const d=new Date(s+'T12:00:00Z');d.setUTCDate(d.getUTCDate()+n);return d.toISOString().slice(0,10)};
 const ctx={URL,localDateStr:d=>d?d.toISOString().slice(0,10):today,parseDiscoveryDate:x=>x||'',db:{autoRun:null,sampleRequests:[],opportunities:[],sampleProfile:{}},discoveryData:{items:[]},sweepIs:x=>x.category==='Sweepstakes',sweepCurrent:x=>({entry:x.entryUrl||'',expired:!!x.expired}),sampleOfferInfo:x=>({offer:x?.entryUrl||''}),reviewSourceUrl:x=>/^https:\/\//.test(x||'')?x:''};
 vm.createContext(ctx);
 vm.runInContext(extract('function normalizeUrl','function isDuplicateOpportunity')+extract('function sanitizeAutoRun','function reviewSourceUrl')+'\nthis.a={sanitizeAutoRun,autoValidDate,autoKey,autoRemember,autoHistory,autoRecorded,autoAliases,autoEnroll,autoUnenroll,autoNextDue,autoIsDue,autoDueItems,autoBoardDone};',ctx);
 const a=ctx.a,one={kind:'sweep',title:'One',url:'https://example.org/listing',entryUrl:'https://sponsor.example/entry?campaign=A',frequency:'one'};
 const key=a.autoKey(one.kind,one.url),alias={...one,url:'https://example.org/another-listing',entryUrl:one.entryUrl+'#tracking'};
 const aliasKey=a.autoKey(alias.kind,alias.url);
 assert(!a.autoValidDate('2026-02-30'));
 ctx.db.autoRun=a.sanitizeAutoRun({items:{[key]:{...one,lastDone:today,retired:true}},log:[{key,date:today,kind:'sweep',action:'done',frequency:'one'}]});
 assert.equal(a.autoNextDue(one,today,key),null);
 a.autoUnenroll(key,true);a.autoEnroll(key,one);
 assert.equal(a.autoNextDue(ctx.db.autoRun.items[key],date(today,7),key),null);
 a.autoEnroll(aliasKey,alias);assert.equal(a.autoNextDue(ctx.db.autoRun.items[aliasKey],date(today,7),aliasKey),null);
 const restored=a.sanitizeAutoRun(JSON.parse(JSON.stringify(ctx.db.autoRun)));
 assert.equal(a.autoHistory(restored,a.autoAliases(alias,aliasKey)).once,true);
 assert.equal(restored.log.length,1);
 // Old logs beyond the former 1000-entry import cutoff still protect one-time campaigns.
 const log=[{key,date:today,kind:'sweep',action:'done',frequency:'one'},...Array.from({length:1005},(_,i)=>({key:'sweep:https://e.example/'+i,date:today,action:'skip'}))];
 assert.equal(a.sanitizeAutoRun({log}).log.length,1006);
 assert.equal(a.sanitizeAutoRun({log}).completed[key].once,true);
 // Daily/weekly windows persist across removal, restore, and changed frequency.
 ctx.db.autoRun=a.sanitizeAutoRun(null);
 const daily={...one,frequency:'daily'};
 a.autoEnroll(key,daily);a.autoRemember(ctx.db.autoRun,a.autoAliases(daily,key),today,false,date(today,1));
 assert(!a.autoIsDue(daily,today,key));assert(a.autoIsDue(daily,date(today,1),key));
 assert(!a.autoIsDue(daily,date(today,-1),key));
 a.autoRemember(ctx.db.autoRun,a.autoAliases(daily,key),today,false,date(today,7));
 assert(!a.autoIsDue(daily,date(today,6),key));assert(a.autoIsDue(daily,date(today,7),key));
 assert(!a.autoIsDue({...daily,deadline:date(today,6)},date(today,7),key));
 assert(a.autoBoardDone({...daily,category:'Sweepstakes'},today));
 ctx.db.autoRun=a.sanitizeAutoRun(null);
 ctx.db.opportunities=[{...daily,category:'Sweepstakes',entryHistory:[{date:today}]}];
 assert(!a.autoIsDue(daily,today,key));assert(a.autoIsDue(daily,date(today,1),key));
 ctx.db.opportunities=[];
 // Distinct campaigns on a different query must not be collapsed; duplicate exact destination is.
 a.autoEnroll(key,daily);a.autoEnroll(aliasKey,{...alias,frequency:'daily'});
 assert.equal(a.autoDueItems('sweep',today).length,1);
 a.autoEnroll('sweep:https://e.example/c',{...daily,url:'https://e.example/c',entryUrl:'https://sponsor.example/entry?campaign=B'});
 assert.equal(a.autoDueItems('sweep',today).length,2);
 const sample={kind:'sample',title:'Manual sample',url:'https://samples.example/offer',entryUrl:'https://sponsor.example/request',frequency:'one',status:'Requested',claimedAt:today};
 ctx.db.sampleRequests=[sample];
 assert.equal(a.autoNextDue(sample,today,a.autoKey('sample',sample.url)),null);
 // Skip and stop never create a completion; skip survives removing/rejoining.
 ctx.db.autoRun=a.sanitizeAutoRun({log:[{key,date:today,kind:'sweep',action:'skip'},{key,date:today,kind:'sweep',action:'stop'}]});
 a.autoEnroll(key,daily);
 assert(!a.autoIsDue(ctx.db.autoRun.items[key],today,key));assert(a.autoIsDue(ctx.db.autoRun.items[key],date(today,1),key));
 assert.equal(Object.keys(ctx.db.autoRun.completed).length,0);
 console.log('Passed durable guided completion migration, same-campaign aliases, one/daily/weekly limits, board overlap, skip and deadline regressions');
}

{
 // Exercise the actual ClearView script in a minimal DOM harness; browser tests cover real layout/focus.
 const clear=html.match(/<script id="clearview-script">([\s\S]*?)<\/script>/)?.[1];
 assert(clear,'ClearView script missing');
 assert.match(html,/<div class="cv-actions"><button id="cvNext"[^>]*>Next<\/button><button id="cvPrev"[^>]*>Back<\/button><button id="cvSkip"[^>]*>Skip guide<\/button><button id="cvSpeak"[^>]*>Read this step<\/button><button id="cvVisit"[^>]*>Show me<\/button>/);
 function launchClearView(initial,items=[]){
  const key='chica.clearview.v1',store=new Map([['fve-v1','existing-records']]),nodes=new Map(),timers=[];
  if(initial!==undefined)store.set(key,JSON.stringify(initial));
  const state={active:null};
  class MockNode{
   constructor(id){this.id=id;this.hidden=false;this.value='';this.checked=false;this.disabled=false;this.open=false;this.dataset={};this.childNodes=[{textContent:id}];this.events={};this.attrs={};const classes=new Set();this.classList={toggle:(k,on)=>on?classes.add(k):classes.delete(k),contains:k=>classes.has(k)};this.style={setProperty:()=>{}};this.isConnected=true}
   setAttribute(k,v){this.attrs[k]=String(v)}
   removeAttribute(k){delete this.attrs[k]}
   focus(){state.active=this}
   scrollIntoView(){}
   append(){}
   querySelector(){return this}
   addEventListener(name,cb){this.events[name]=cb}
   showModal(){this.open=true}
   close(){this.open=false;this.events.close?.()}
   cancel(){this.events.cancel?.({preventDefault(){}});if(this.open)this.close()}
   click(){this.onclick?.()}
  }
  const get=id=>{if(['discoveryList','sampleList'].includes(id))return null;assert(html.includes('id="'+id+'"')||id==='root'||id==='body',id+' not in HTML');if(!nodes.has(id))nodes.set(id,new MockNode(id));return nodes.get(id)};
  const root=get('root'),body=get('body');body.dataset.view='today';
  const nav=['today','discoveries','samples','sweepstakes','settings'].map(view=>{const b=get(view);b.dataset.tab=view;b.onclick=()=>{body.dataset.view=view};return b});
  const document={documentElement:root,body,get activeElement(){return state.active},getElementById:get,querySelectorAll:sel=>sel==='.tabs [data-tab]'?nav:[],querySelector:sel=>sel==='dialog[open]'&&get('cvDialog').open?get('cvDialog'):null,createElement:()=>new MockNode('new')};
  const ctx={document,discoveryData:{items},window:{},URLSearchParams,location:{search:''},localStorage:{getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,v)},MutationObserver:class{observe(){}},setTimeout:fn=>timers.push(fn),requestAnimationFrame:fn=>fn()};
  vm.createContext(ctx);vm.runInContext(clear,ctx);for(const fn of timers.splice(0))fn();
  return {get,root,store,key,body,state};
 }
 let h=launchClearView();
 assert(h.get('cvDialog').open,'first-run chooser must open');
 assert(h.get('cvSetup').hidden);
 assert(h.get('cvClose').hidden,'first-run chooser has no close control');
 h.get('cvDialog').cancel();
 assert(!h.store.has(h.key),'Escape must not persist an unchosen display');
 h.get('cvTour').click();h.get('cvSkip').click();
 assert(!h.store.has(h.key),'Replay after unchosen Escape may not persist an implicit choice');
 h=launchClearView();
 h.get('cvChooseClear').click();
 assert.equal(h.get('cvHeading').textContent,'Make ClearView yours');
 assert(h.get('cvClose').hidden,'first-run setup must not have a close control');
 assert(h.root.classList.contains('cv'));
 assert.equal(h.get('cvOne').checked,true,'first ClearView setup defaults to one offer');
 h.get('cvColor').value='yellowlight';h.get('cvColor').onchange();
 h.get('cvDialog').cancel();
 assert(!h.root.classList.contains('cv'),'cancel setup rolls preview back');
 assert(!h.store.has(h.key));
 h.get('cvOpen').click();h.get('cvChooseClear').click();
 h.get('cvColor').value='yellowlight';h.get('cvColor').onchange();
 h.get('cvSave').click();
 assert(h.get('cvDialog').open&&!h.get('cvGuide').hidden);
 assert.equal(h.get('cvStep').textContent,'Step 1 of 6');
 assert.equal(h.state.active.id,'cvTitle');
 assert.equal(JSON.parse(h.store.get(h.key)).guide,'new');
 h.get('cvNext').click();assert.match(h.get('cvText').textContent,/Index counts represent source records, not verified opportunities/);
 h.get('cvSkip').click();
 assert(!h.get('cvDialog').open);
 assert.equal(JSON.parse(h.store.get(h.key)).guide,'skipped');
 assert.equal(h.get('cvFirstMove').hidden,false);
 h.get('cvFirstAll').click();
 assert.equal(h.body.dataset.view,'discoveries');
 assert(h.get('cvFirstMove').hidden);
 assert.equal(h.store.get('fve-v1'),'existing-records');
 const saved=JSON.parse(h.store.get(h.key));
 h=launchClearView(saved,[{},{}]);
 assert(!h.get('cvDialog').open,'saved choice suppresses first run');
 assert.equal(h.root.dataset.cvColor,'yellowlight');
 h.get('cvDisplaySetup').click();h.get('cvColor').value='black';h.get('cvColor').onchange();h.get('cvClose').click();
 assert.equal(h.root.dataset.cvColor,'yellowlight');
 assert.equal(JSON.parse(h.store.get(h.key)).color,'yellowlight');
 h.get('cvDisplayReplay').click();
 h.get('cvNext').click();assert.match(h.get('cvText').textContent,/2 source records.*not a count of verified opportunities/);
 h.get('cvNext').click();h.get('cvNext').click();
 assert.match(h.get('cvText').textContent,/unknown, unclear or unrecognized/);assert.match(h.get('cvText').textContent,/Skip known fees/);assert.match(h.get('cvText').textContent,/verified eligibility, the item and delivery costs/);
 for(let i=0;i<3;i++)h.get('cvNext').click();
 assert.equal(JSON.parse(h.store.get(h.key)).guide,'done');
 h.get('cvOpen').click();h.get('cvChooseStandard').click();
 assert(!h.root.classList.contains('cv'));
 assert.equal(JSON.parse(h.store.get(h.key)).mode,'standard');
 assert.equal(h.store.get('fve-v1'),'existing-records');
 h=launchClearView();
 h.get('cvChooseStandard').click();
 assert(!h.get('cvDialog').open);
 assert.equal(JSON.parse(h.store.get(h.key)).mode,'standard');
 console.log('Passed ClearView first-choice dismissal, preview rollback, optional guided onboarding, replay and record preservation assertions');
}

{
/* CC-002 defensive public evidence adapter checks; no user actions or network. */
const assert=require('node:assert/strict');
const {readPublicEvidence:e}=require('../scripts/discovery-evidence.js');
const today='2026-12-30';
const record={status:'listed',source:'TrySpree by-mail sample listing',url:'https://example.org/offer',sampleRoute:'direct',sampleCostEvidence:'free-delivery',
  sampleEvidenceType:'official',sampleEvidenceUrl:'https://brand.example/terms',
  sampleCheckedOn:'2026-12-29',closeDate:'2026-12-31',
  evidence:{schemaVersion:1,sourceKind:'third-party-listing',
    eligibilityState:'unverified',userVerificationState:'not-verified',
    costState:'source-reports-free-delivery',costCheckedOn:'2026-12-29',
    deadlineState:'date-reported',deadline:'2026-12-31'}};
const withEv=(patch,raw={})=>({...record,...raw,evidence:{...record.evidence,...patch}});
const valid=e(record,today);
assert.equal(valid.sourceKind,'third-party-listing');
assert.equal(valid.costState,'source-reports-free-delivery');
assert.equal(valid.deadlineState,'date-reported');
assert.equal(valid.userVerificationState,'not-verified');
assert.equal(e(withEv({eligibilityState:'eligible',userVerificationState:'verified-by-user'}),today).eligibilityState,'unverified');
assert.equal(e(withEv({userVerificationState:'verified-by-user'}),today).userVerificationState,'not-verified');
assert.equal(e({...record,evidence:undefined},today).costState,'unknown');
assert.equal(e(withEv({schemaVersion:99}),today).schemaState,'unsupported');
assert.equal(e(withEv({schemaVersion:99}),today).costState,'unknown');
assert.equal(e(withEv({schemaVersion:'1'}),today).costState,'unknown');
assert.equal(e({...record,status:'directory'},today).sourceKind,'directory');
assert.equal(e({...record,status:'directory'},today).costState,'not-applicable');
assert.equal(e(withEv({}, {sampleCostEvidence:'fee-required'}),today).costState,'known-fee');
assert.equal(e(withEv({costState:'known-fee',schemaVersion:99}),today).costState,'known-fee');
assert.equal(e(withEv({costState:'mystery'}),today).costState,'unrecognized');
assert.equal(e(withEv({sourceKind:'verified-by-user'}),today).sourceKind,'unclassified-listing');
assert.equal(e(withEv({sourceKind:'official-listing'},{source:'Grants.gov public API',url:'https://www.grants.gov/offer'}),today).sourceKind,'official-listing');
assert.equal(e(withEv({sourceKind:'official-listing'},{source:'Grants.gov public API',url:'https://notgrants.gov/offer'}),today).sourceKind,'unclassified-listing');
assert.equal(e(withEv({}, {sampleEvidenceUrl:'https://user@brand.example/terms'}),today).costState,'unknown');
assert.equal(e(withEv({}, {sampleEvidenceUrl:'javascript:alert(1)'}),today).costState,'unknown');
assert.equal(e(withEv({}, {sampleEvidenceType:'third-party'}),today).costState,'unknown');
assert.equal(e(withEv({}, {sampleRoute:'stale'}),today).costState,'unknown');
assert.equal(e(withEv({costCheckedOn:'2026-12-15'},{sampleCheckedOn:'2026-12-15'}),today).costState,'unknown');
assert.equal(e(withEv({costCheckedOn:'2026-12-16'},{sampleCheckedOn:'2026-12-16'}),today).costState,'source-reports-free-delivery');
assert.equal(e(withEv({costCheckedOn:'2027-01-01'},{sampleCheckedOn:'2027-01-01'}),today).costState,'unknown');
assert.equal(e(withEv({costState:'source-reports-free-item'},{sampleCostEvidence:'free-item'}),today).costState,'source-reports-free-item');
assert.equal(e(record,'2027-01-01').deadlineState,'expired');
assert.equal(e(record,'2026-12-31').deadlineState,'date-reported');
assert.equal(e(withEv({deadline:'2026-02-30'}),today).deadlineState,'invalid');
assert.equal(e(withEv({deadline:''}),today).deadlineState,'invalid');
assert.equal(e(withEv({deadline:'2027-01-01'}),today).deadlineState,'conflicting');
assert.equal(e(withEv({},{sampleOfferDeadline:'2027-01-01'}),today).deadlineState,'conflicting');
assert.equal(e(withEv({},{dateState:'anomalous'}),today).deadlineState,'invalid');
assert.equal(e({closeDate:'2026-12-29'},today).deadlineState,'expired');
assert.equal(e({closeDate:'2026-12-31'},today).deadlineState,'not-reported');
assert.equal(e({},today).userVerificationState,'not-verified');
assert.equal(e(null,today).costState,'unknown');
assert.throws(()=>e(record,'bogus'),TypeError);
const before=JSON.stringify(record);e(record,today);assert.equal(JSON.stringify(record),before);
console.log('Passed 39 public evidence adapter assertions (legacy, fee, expiration, source claims and no user verification)');

}

{
 const assert=require('node:assert/strict'),e=require('../scripts/discovery-evidence.js');
 const today='2026-12-31',date='2027-01-15';
 const base={title:'Synthetic offer',status:'listed',url:'https://example.org/offer',source:'TrySpree by-mail sample listing',closeDate:date,sampleRoute:'direct',sampleCheckedOn:today,sampleCostEvidence:'free-item',sampleEvidenceUrl:'https://brand.example/terms',sampleEvidenceType:'official',evidence:{schemaVersion:1,sourceKind:'third-party-listing',costState:'source-reports-free-item',costCheckedOn:today,deadlineState:'date-reported',deadline:date}};
 const describe=row=>e.describePublicEvidence(e.readPublicEvidence(row,today));
 assert.match(describe(base).cost,/free item; delivery cost unconfirmed/);
 assert.match(describe(base).deadline,/Source-reported deadline: 2027-01-15.*availability unconfirmed/);
 assert.match(describe({...base,evidence:{...base.evidence,schemaVersion:2}}).cost,/Total cost not confirmed/);
 assert.match(describe({...base,evidence:{...base.evidence,schemaVersion:2}}).kind,/not verified/);
 assert.match(describe({...base,status:'directory'}).kind,/Reference directory/);
 assert.equal(describe({...base,status:'directory'}).blocked,true);
 assert.equal(describe({...base,requiredCost:'5 USD'}).blocked,true);
 assert.match(describe({...base,shippingCost:'.50'}).cost,/fee recorded — blocked/);
 assert.match(describe({...base,requiredCost:'5 maybe'}).cost,/unclear/);
 assert.match(describe({...base,dateState:'expired'}).deadline,/Expired/);
 assert.match(describe({...base,sampleOfferDeadline:'2027-01-16'}).deadline,/Conflicting dates/);
 assert.match(describe({...base,closeDate:'2027-02-30'}).deadline,/invalid/);
 assert.match(describe({...base,sampleCostEvidence:'free-delivery',evidence:{...base.evidence,costState:'source-reports-free-delivery'}}).cost,/free delivery; item cost unconfirmed/);
 assert.match(describe({...base,evidence:{...base.evidence,userVerificationState:'verified-by-user'}}).kind,/not verified/);
 const ctx={ChicaEvidence:e,localDateStr:()=>today,parseDiscoveryDate:s=>typeof s==='string'?s:'',vDate:s=>typeof s==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(s),esc:s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))};
 vm.createContext(ctx);
 vm.runInContext(extract('function publicEvidenceFor','function matchingEvidence')+'\nthis.card={publicEvidenceFor,publicEvidenceHtml,publicEvidenceBlocked,evidenceSourceHtml};',ctx);
 assert.match(ctx.card.publicEvidenceHtml(base),/Status:.*Third-party listing — not verified/);
 assert.match(ctx.card.publicEvidenceHtml(base,'Your estimate <unsafe>'),/Your estimate &lt;unsafe&gt;/);
 assert.match(ctx.card.publicEvidenceHtml({...base,requiredCost:'5 USD'}),/data-evidence-tone="blocked"/);
 assert.equal(ctx.card.publicEvidenceBlocked({...base,status:'directory'}),true);
 assert.equal(ctx.card.publicEvidenceBlocked({...base,requiredCost:5}),true);
 assert.equal(ctx.card.publicEvidenceBlocked(base),false);
 assert.match(ctx.card.publicEvidenceHtml(null),/Total cost not confirmed/);
 assert.match(ctx.card.evidenceSourceHtml('Source <script>','https://example.org'),/Source &lt;script&gt;/);
 assert.match(ctx.card.evidenceSourceHtml('', 'https://example.org'),/https:\/\/example.org/);
 assert.match(ctx.card.evidenceSourceHtml('',''),/Not recorded/);
 assert.match(ctx.card.evidenceSourceHtml('Official source','', 'Agency <unsafe>'),/Agency &lt;unsafe&gt;/);
 assert.match(ctx.card.publicEvidenceHtml({...base,evidence:undefined}),/Recorded date:.*2027-01-15 — unverified/);
 delete ctx.ChicaEvidence;
 assert.match(ctx.card.publicEvidenceHtml(base),/evidence unavailable/);
 assert.match(ctx.card.publicEvidenceHtml({...base,evidence:{costState:'known-fee'}}),/Required fee recorded — blocked/);
 console.log('Passed evidence-card label, conservative source claim, blocked fee, expired, legacy and offline HTML assertions');
}

{
 // CC-T05: run exact production import, evidence, and source-count functions without network or user data.
 const ctx={ChicaEvidence:require('../scripts/discovery-evidence.js'),localDateStr:()=> '2026-12-31',
   intelFresh:()=>fresh,normalizeUrl:v=>v||'',sampleTitleKey:v=>String(v).toLowerCase(),
   parseDiscoveryDate:v=>v||'',vDate:v=>/^\d{4}-\d{2}-\d{2}$/.test(v),
   crypto:{randomUUID:()=>String(++seq)},db:{sampleRequests:[]},discoveryData:{items:[]}};
 let fresh=true,seq=0;
 vm.createContext(ctx);
 vm.runInContext(extract('function importSampleDiscoveries()','/* CC-004')+extract('function publicEvidenceFor','function publicEvidenceHtml')+extract('function discoveryRecordSummary','function updateScanMeta')+'\nthis.cc={importSampleDiscoveries,sampleImportSummary,discoveryRecordSummary};',ctx);
 const base={title:'Synthetic unknown-cost sample',url:'https://example.org/unknown',category:'Free sample — official offer review required',
   status:'listed',dateState:'none',closeDate:'',evidence:{schemaVersion:1,sourceKind:'third-party-listing',eligibilityState:'unverified',userVerificationState:'not-verified',costState:'unknown',deadlineState:'not-reported',deadline:''}};
 const expired={...base,title:'Expired alternate deadline',url:'https://example.org/expired',sampleOfferDeadline:'2026-12-27',evidence:{...base.evidence,deadlineState:'expired',deadline:'2026-12-27'}};
 const fee={...base,title:'Required fee',url:'https://example.org/fee',sampleCostEvidence:'fee-required',evidence:{...base.evidence,costState:'known-fee'}};
 const directory={...base,title:'Directory',url:'https://example.org/directory',status:'directory',evidence:{...base.evidence,sourceKind:'directory'}};
 ctx.discoveryData.items=[base,expired,fee,directory];
 const heldHistory={id:'historic',title:expired.title,url:expired.url,status:'Received',cost:'unknown'};
 ctx.db.sampleRequests=[heldHistory];
 const before=JSON.stringify(heldHistory),report=ctx.cc.importSampleDiscoveries();
 assert.equal(report.added,1);assert.equal(report.expired,1);assert.equal(report.fee,1);
 assert.equal(ctx.db.sampleRequests.length,2);assert.equal(ctx.db.sampleRequests[0].cost,'unknown');
 assert.equal(JSON.stringify(heldHistory),before);
 assert.match(ctx.cc.sampleImportSummary(report),/1 new lead added. 2 held back: 1 expired \/ 1 required fee/);
 assert.equal(ctx.cc.importSampleDiscoveries().added,0);
 fresh=false;assert.equal(ctx.cc.importSampleDiscoveries().added,0);assert.match(ctx.cc.sampleImportSummary(ctx.cc.importSampleDiscoveries()),/stale scan/);
 fresh=true;delete ctx.ChicaEvidence;ctx.db.sampleRequests=[];
 assert.equal(ctx.cc.importSampleDiscoveries().added,1);assert.equal(ctx.db.sampleRequests[0].title,base.title);
 const s=ctx.cc.discoveryRecordSummary;
 const data={items:[base,directory],evidenceSummary:{schemaVersion:1,sourceRecords:2,sourceKinds:{'third-party-listing':1,directory:1}}};
 assert.match(s(data),/2 source records · 1 reference directory · Not verified offers/);
 assert.match(s({...data,evidenceSummary:{...data.evidenceSummary,sourceKinds:{directory:3}}}),/Directory count unavailable/);
 assert.match(s({items:[]}),/0 source records · Directory count unavailable/);
 assert.match(s({}),/count unavailable/);
 console.log('Passed sample import gate, history, stale/offline evidence fallback, and honest source-count regressions');
}
