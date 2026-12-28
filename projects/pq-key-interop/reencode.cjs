// Read one of the published PKCS#8 fixtures from the test driver, in memory.
const { createPrivateKey } = require("node:crypto");
const { readFileSync } = require("node:fs");

const key = createPrivateKey({ key: readFileSync(0), format: "der", type: "pkcs8" });
process.stdout.write(key.export({ format: "der", type: "pkcs8" }));
