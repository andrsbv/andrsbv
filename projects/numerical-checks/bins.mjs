// Execute the imported D3 code. Python supplies every input and checks the result.
import {readFileSync} from "node:fs";
import {resolve} from "node:path";
import {pathToFileURL} from "node:url";

const {default: bin} = await import(pathToFileURL(resolve(process.argv[2], "src/bin.js")));
const cases = JSON.parse(readFileSync(0, "utf8"));

function assign(histogram, values) {
  const result = Array(values.length).fill(-1);
  const rows = values.map((x, i) => ({x, i}));
  histogram.value(row => row.x)(rows).forEach((bucket, j) => {
    for (const {i} of bucket) {
      if (result[i] !== -1) throw Error("an input appeared twice");
      result[i] = j;
    }
  });
  return result;
}

const output = cases.map(({domain, count, values}) => {
  const regular = bin().domain(domain).thresholds(count);
  const bins = regular([]);
  if (bins[0].x0 !== domain[0] || bins.at(-1).x1 !== domain[1] ||
      bins.some((b, i) => !(b.x0 < b.x1) || (i && bins[i - 1].x1 !== b.x0))) {
    throw Error("unexpected histogram partition");
  }
  const cuts = bins.slice(1).map(b => b.x0);
  if (!values) return cuts;
  const explicit = bin().domain(domain).thresholds(cuts);
  return [assign(regular, values), assign(explicit, values)];
});
process.stdout.write(JSON.stringify(output));
