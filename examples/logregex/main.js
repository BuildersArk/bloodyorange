const re = /(GET|POST) \/api\/v[0-9]+\/users\/[0-9]+ HTTP\/1\.1" 5[0-9][0-9] /;
const text = require("fs").readFileSync(0, "utf8");
const out = [];
for (const line of text.split("\n")) if (re.test(line)) out.push(line, "\n");
process.stdout.write(out.join(""));
