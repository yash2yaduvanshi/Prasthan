// Reads a photo in the browser. Used only when the server has no Tesseract, such as on a Windows laptop.

/** Grey, large enough, and dark text on white: what the reader does best with. */
async function prepare(file: File): Promise<HTMLCanvasElement> {
  const image = await createImageBitmap(file, { imageOrientation: "from-image" });
  const scale = image.width < 1400 ? Math.min(3, 1400 / image.width) : Math.min(1, 3000 / image.width);
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(image.width * scale);
  canvas.height = Math.min(6000, Math.round(image.height * scale));
  const ctx = canvas.getContext("2d", { willReadFrequently: true })!;
  ctx.fillStyle = "#fff";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.imageSmoothingQuality = "high";
  ctx.drawImage(image, 0, 0, canvas.width, Math.round(image.height * scale));
  const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height);
  const d = pixels.data;
  let sum = 0;
  for (let i = 0; i < d.length; i += 4) {
    const grey = 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
    d[i] = d[i + 1] = d[i + 2] = grey;
    sum += grey;
  }
  if (sum / (d.length / 4) < 110) for (let i = 0; i < d.length; i += 4) d[i] = d[i + 1] = d[i + 2] = 255 - d[i];
  ctx.putImageData(pixels, 0, 0);
  return canvas;
}

export async function readPhoto(file: File, onProgress: (percent: number) => void): Promise<string> {
  const canvas = await prepare(file);
  const { createWorker, PSM } = await import("tesseract.js");
  const base = window.location.origin + "/ocr";
  const worker = await createWorker(["eng", "hin"], 1, {
    workerPath: base + "/worker.min.js", corePath: base, langPath: base, workerBlobURL: false,
    logger: (m) => { if (m.status === "recognizing text") onProgress(Math.round(m.progress * 100)); },
  });
  try {
    await worker.setParameters({ tessedit_pageseg_mode: PSM.SINGLE_BLOCK });
    return (await worker.recognize(canvas)).data.text;
  } finally {
    await worker.terminate();
  }
}
