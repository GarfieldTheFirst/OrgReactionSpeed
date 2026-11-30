// Liest Handlungsfelder, Prinzipien, Zusammenhänge und Kernbefund aus dem Leitfaden (index.html) und gibt sie als JSON aus.
// Aufruf: node tools/evidenz/leitfaden.js index.html > leitfaden.json
const fs = require("fs");
const html = fs.readFileSync(process.argv[2], "utf8");
const a = html.indexOf("const HF={"), b = html.indexOf("const STK=");
if (a < 0 || b < a) throw new Error("Datenblock im Leitfaden nicht gefunden");
const d = new Function(html.slice(a, b) + ";return {HF,P,ZUS,EV};")();
const m = html.match(/<p class="big">([\s\S]*?)<\/p>/);
if (!m) throw new Error("Kernbefund im Leitfaden nicht gefunden");
d.kern = m[1].replace(/<[^>]+>/g, "").replace(/\s+/g, " ").trim();
const f = html.match(/Fassung \d+ vom \d+\. [A-Za-zä]+ \d{4}/);
d.fassung = f ? f[0] : "";
process.stdout.write(JSON.stringify(d));
