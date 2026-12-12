// Copies the pipeline output into the app as an offline fallback / demo dataset.
import { copyFileSync, existsSync } from "node:fs";
const src = new URL("../../outputs/results.json", import.meta.url);
const dst = new URL("../src/demoData.json", import.meta.url);
if (existsSync(src)) { copyFileSync(src, dst); console.log("synced outputs/results.json -> src/demoData.json"); }
else console.warn("outputs/results.json not found - run `python -m analytics.pipeline` first");
