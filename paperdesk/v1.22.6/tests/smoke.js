const H = require("./_harness.js");
const files = ["core","charges","quotes","engine","bands","flow","chain","replay","hold","auto","panel-css","stats","strategy"];
const { PD } = H.boot({ files, quiet: true });
console.log("PD keys:", Object.keys(PD).sort().join(" "));
console.log("blankState ok:", !!PD.blankState().settings);
console.log("bands read (cold):", JSON.stringify(PD.B.read("NFO:X", {atp:100,ltp:101,vol:1})));
console.log("istNow:", PD.E.istNow().toISOString());
