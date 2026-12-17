import fs from "fs";
const txt = fs.readFileSync("oM_literal.txt","utf8");
const oM = eval("(" + txt + ")");   // literal confiavel (extraido do proprio bundle)
fs.writeFileSync("openvaim_oM.json", JSON.stringify(oM));
console.log("armas no oM:", Object.keys(oM).length);
console.log(Object.keys(oM).join(", "));
