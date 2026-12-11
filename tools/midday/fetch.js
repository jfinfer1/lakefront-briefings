// Run in the built-in browser on any investing.com page (javascript_tool). Returns JSON for build.py.
const M={corn:[8918,'/commodities/us-corn','Corn','grains'],beans:[8916,'/commodities/us-soybeans','Soybeans','grains'],wheat:[8917,'/commodities/us-wheat','Wheat','grains'],
lc:[8914,'/commodities/live-cattle','Live Cattle','livestock'],fc:[961618,'/commodities/feed-cattle','Feeder Cattle','livestock'],hogs:[8913,'/commodities/lean-hogs','Lean Hogs','livestock'],
crude:[8849,'/commodities/crude-oil','Crude Oil','energy'],ng:[8862,'/commodities/natural-gas','Natural Gas','energy'],
es:[8839,'/indices/us-spx-500-futures','E-mini S&P 500','indices'],nq:[8874,'/indices/nq-100-futures','E-mini Nasdaq 100','indices']};
const today=new Date().toLocaleDateString('en-CA',{timeZone:'America/Chicago'});
const out={fetched_at:new Date().toISOString(),date:today,markets:{}};
await Promise.all(Object.entries(M).map(async([k,[id,page,name,group]])=>{const r={name,group};try{
 const j=await (await fetch(`https://api.investing.com/api/financialdata/historical/${id}?start-date=${today}&end-date=${today}&time-frame=Daily&add-missing-rows=false`,{headers:{'domain-id':'www'}})).json();
 const d=j.data&&j.data[0]; if(d){r.row=d.rowDate;r.last=d.last_closeRaw??parseFloat(String(d.last_close).replace(/,/g,''));r.pct=d.change_precentRaw;r.high=d.last_maxRaw;r.low=d.last_minRaw;}
 const t=new DOMParser().parseFromString(await (await fetch(page)).text(),'text/html').body.textContent;
 r.month=(t.match(/Month([A-Z][a-z]{2} \d{2})/)||[])[1]||null;
}catch(e){r.error=String(e)} out.markets[k]=r;}));
JSON.stringify(out)
