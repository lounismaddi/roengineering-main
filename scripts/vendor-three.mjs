import { copyFileSync, mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url";

const root = new URL("../", import.meta.url);
const vendorDirectory = new URL("static/vendor/", root);
mkdirSync(fileURLToPath(vendorDirectory), { recursive: true });

copyFileSync(
  fileURLToPath(new URL("node_modules/three/build/three.module.js", root)),
  fileURLToPath(new URL("three.module.js", vendorDirectory)),
);
copyFileSync(
  fileURLToPath(new URL("node_modules/three/build/three.core.js", root)),
  fileURLToPath(new URL("three.core.js", vendorDirectory)),
);
copyFileSync(
  fileURLToPath(new URL("node_modules/three/LICENSE", root)),
  fileURLToPath(new URL("THREE-LICENSE.txt", vendorDirectory)),
);
