// Execute the imported D3 code. Python supplies every input and checks the result.
import {readFileSync} from "node:fs";
import {resolve} from "node:path";
import {pathToFileURL} from "node:url";

const {default: bin} = await import(pathToFileURL(resolve(process.argv[2], "src/bin.js")));
const cases = JSON.parse(readFileSync(0, "utf8"));

function assign(histogram, values, partition) {
  const result = Array(values.length).fill(-1);
  const rows = values.map((x, i) => ({x, i}));
  const bins = histogram.value(row => row.x)(rows);
  if (bins.length !== partition.length || bins.some((b, i) =>
    b.x0 !== partition[i].x0 || b.x1 !== partition[i].x1)) {
    throw Error("the probes changed the partition");
  }
  bins.forEach((bucket, j) => {
    for (const {i} of bucket) {
      if (result[i] !== -1) throw Error("an input appeared twice");
      result[i] = j;
    }
  });
  return result;
}

const output = cases.map(({domain, count, values, automatic = false}) => {
  const regular = bin().thresholds(count);
  if (!automatic) regular.domain(domain);
  const bins = regular(domain);
  const extent = [bins[0].x0, bins.at(-1).x1];
  if (extent[0] > domain[0] || extent[1] < domain[1] ||
      (!automatic && (extent[0] !== domain[0] || extent[1] !== domain[1])) ||
      bins.some((b, i) => !(b.x0 < b.x1) || (i && bins[i - 1].x1 !== b.x0))) {
    throw Error("unexpected histogram partition");
  }
  const cuts = bins.slice(1).map(b => b.x0);
  if (!values) return automatic ? {extent, cuts} : cuts;
  const explicit = bin().domain(extent).thresholds(cuts);
  return [assign(regular, values, bins), assign(explicit, values, bins)];
});
process.stdout.write(JSON.stringify(output));
