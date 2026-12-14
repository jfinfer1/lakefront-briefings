// Big-move alert: run in the built-in browser on an investing.com page (javascript_tool) after replacing __ID__
// with the market's investing id from fetch.js (M[key][0]). Returns a JSON string of today's session 15-min bars [t,o,h,l,c].
const r = await fetch('https://api.investing.com/api/financialdata/__ID__/historical/chart/?period=P1D&interval=PT15M&pointscount=120', {headers: {'domain-id': 'www'}}).then(r => r.json());
JSON.stringify((r.data || []).map(b => b.slice(0, 5)))
