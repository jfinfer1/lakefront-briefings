// Run in the built-in browser on any investing.com page (javascript_tool). Returns JSON for build.py.
const M={corn:[8918,'/commodities/us-corn'],beans:[8916,'/commodities/us-soybeans'],wheat:[8917,'/commodities/us-wheat'],meal:[8919,'/commodities/us-soybean-meal'],soyoil:[8915,'/commodities/us-soybean-oil'],oats:[959199,'/commodities/oats'],rice:[13916,'/commodities/rough-rice'],
lc:[8914,'/commodities/live-cattle'],fc:[961618,'/commodities/feed-cattle'],hogs:[8913,'/commodities/lean-hogs'],
crude:[8849,'/commodities/crude-oil'],ng:[8862,'/commodities/natural-gas'],rbob:[954867,'/commodities/gasoline-rbob'],ho:[8988,'/commodities/heating-oil'],eth:[961732,'/commodities/ethanol-futures'],
gold:[8830,'/commodities/gold'],silver:[8836,'/commodities/silver'],copper:[8831,'/commodities/copper'],plat:[8910,'/commodities/platinum'],pall:[8883,'/commodities/palladium'],
cocoa:[8894,'/commodities/us-cocoa'],coffee:[8832,'/commodities/us-coffee-c'],sugar:[8869,'/commodities/us-sugar-no11'],cotton:[8851,'/commodities/us-cotton-no.2'],oj:[8891,'/commodities/orange-juice'],
dx:[8827,'/quotes/us-dollar-index'],eur:[1055979,null],gbp:[1055975,null],
es:[8839,'/indices/us-spx-500-futures'],ym:[8873,'/indices/us-30-futures'],nq:[8874,'/indices/nq-100-futures'],
zb:[8907,'/rates-bonds/us-30-yr-t-bond'],zn:[8880,'/rates-bonds/us-10-yr-t-note'],zf:[8905,'/rates-bonds/us-5-yr-t-note'],
btc:[945629,null],ethc:[1058142,null]};
const today=new Date().toLocaleDateString('en-CA',{timeZone:'America/Chicago'});
const from=new Date(Date.now()-10*864e5).toLocaleDateString('en-CA',{timeZone:'America/Chicago'});
const out={fetched_at:new Date().toISOString(),date:today,markets:{}};
await Promise.all(Object.entries(M).map(async([k,[id,page]])=>{const r={};try{
 // pull ~10 days: investing adds a Sunday-evening row, so the prior settlement = last weekday row before today
 const j=await (await fetch(`https://api.investing.com/api/financialdata/historical/${id}?start-date=${from}&end-date=${today}&time-frame=Daily&add-missing-rows=false`,{headers:{'domain-id':'www'}})).json();
 const rows=(j.data||[]).map(x=>({...x,iso:new Date(x.rowDate+' 12:00').toLocaleDateString('en-CA')}));
 const d=rows.find(x=>x.iso===today); const p=rows.find(x=>x.iso<today&&![0,6].includes(new Date(x.iso+'T12:00').getDay()));
 if(d){r.last=d.last_closeRaw;r.open=d.last_openRaw;r.pct=d.change_precentRaw;
  if(p){r.prev=p.last_closeRaw;const sun=rows.find(x=>x.iso<today&&x.iso>p.iso);if(sun)r.open=sun.last_openRaw;r.pct=(+d.last_closeRaw/ +p.last_closeRaw-1)*100;}}
 if(page){const t=new DOMParser().parseFromString(await (await fetch(page)).text(),'text/html').body.textContent;r.month=(t.match(/Month([A-Z][a-z]{2} \d{2})/)||[])[1]||null;}
}catch(e){r.error=String(e).slice(0,80)} out.markets[k]=r;}));
JSON.stringify(out)
