import fs from "fs";
const txt = fs.readFileSync("hN_literal.txt","utf8");
const hN = eval("(" + txt + ")");
fs.writeFileSync("openvaim_hN.json", JSON.stringify(hN));
console.log("armas no hN:", Object.keys(hN).length, "=>", Object.keys(hN).join(", "));
