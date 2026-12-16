// Puts the photo reader's files in public/ocr, so they come from our own site and not a CDN.
import { copyFileSync, mkdirSync } from "node:fs";

const files = [
  "tesseract.js/dist/worker.min.js",
  "tesseract.js-core/tesseract-core-lstm.wasm.js",
  "tesseract.js-core/tesseract-core-simd-lstm.wasm.js",
  "tesseract.js-core/tesseract-core-relaxedsimd-lstm.wasm.js",
  "@tesseract.js-data/eng/4.0.0_best_int/eng.traineddata.gz",
  "@tesseract.js-data/hin/4.0.0_best_int/hin.traineddata.gz",
];
mkdirSync("public/ocr", { recursive: true });
for (const file of files) copyFileSync("node_modules/" + file, "public/ocr/" + file.split("/").pop());
