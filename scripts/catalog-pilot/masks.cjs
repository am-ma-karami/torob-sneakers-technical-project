// Offline, macOS 14+. Use a fresh work directory per catalog snapshot,
// containing Xenova/slimsam-77-uniform's two unquantized ONNX models.
// NODE_PATH must include sharp and onnxruntime-node. Run from repository root:
// node scripts/catalog-pilot/{masks,render,publish}.cjs WORK CACHE.json (in order).
const ort = require("onnxruntime-node"),
  sharp = require("sharp"),
  fs = require("node:fs"),
  path = require("node:path");
const pilot = require("./sources.json");
const rows = JSON.parse(fs.readFileSync(process.argv[3]))
  .filter((r) => !pilot.some((p) => p.id === r.shoe_id))
  .map((r) => ({ ...r, path: path.resolve(r.path) }));
process.chdir(process.argv[2]);
for (const dir of ["masks", "refined"]) fs.mkdirSync(dir);
for (let i = 0; i < rows.length; i += 20) {
  require("node:child_process").execFileSync(
    "/usr/bin/osascript",
    [
      "-l",
      "JavaScript",
      path.join(__dirname, "foreground.js"),
      ...rows
        .slice(i, i + 20)
        .flatMap((r) => [r.path, path.resolve("masks/" + r.shoe_id + ".png")]),
    ],
    { stdio: "inherit" },
  );
}
for (const r of rows) fs.accessSync("masks/" + r.shoe_id + ".png");
const opts = { intraOpNumThreads: 2, interOpNumThreads: 1 };
(async () => {
  const enc = await ort.InferenceSession.create("vision_encoder.onnx", opts);
  const dec = await ort.InferenceSession.create(
    "prompt_encoder_mask_decoder.onnx",
    opts,
  );

  for (const r of rows) {
    if (!r.url.includes("/product_primary/")) continue;
    const id = r.shoe_id;
    const photo = sharp(r.path),
      { width: w, height: h } = await photo.metadata(),
      scale = 1024 / Math.max(w, h);
    const pix = await photo
      .removeAlpha()
      .resize(1024, 1024, {
        fit: "contain",
        position: "left top",
        background: "#7c7468",
      })
      .raw()
      .toBuffer();
    const n = 1024 * 1024,
      t = new Float32Array(n * 3);
    for (let c = 0; c < 3; c++) {
      const a = [0.485, 0.456, 0.406][c],
        b = [0.229, 0.224, 0.225][c];
      for (let j = 0; j < n; j++) t[c * n + j] = (pix[3 * j + c] / 255 - a) / b;
    }
    const em = await enc.run({
      pixel_values: new ort.Tensor("float32", t, [1, 3, 1024, 1024]),
    });
    // Pick a coherent shoe silhouette across single-part and whole-object masks.
    // The repeated laboratory setup places the foreground shoe on the right.
    const groups = [
      [
        [0.53, 0.7, 1],
        [0.7, 0.69, 1],
        [0.65, 0.55, 1],
        [0.29, 0.62, 0],
        [0.68, 0.28, 0],
        [0.44, 0.89, 0],
        [0.74, 0.32, 0],
        [0.5, 0.4, 0],
        [0.63, 0.757, 1],
      ],
      [
        [0.59, 0.66, 1],
        [0.68, 0.64, 1],
        [0.51, 0.7, 1],
        [0.28, 0.6, 0],
        [0.67, 0.24, 0],
        [0.45, 0.87, 0],
      ],
      [
        [0.52, 0.71, 1],
        [0.72, 0.68, 1],
        [0.64, 0.57, 1],
        [0.64, 0.73, 1],
        [0.48, 0.67, 1],
        [0.37, 0.68, 0],
        [0.31, 0.45, 0],
        [0.69, 0.36, 0],
        [0.61, 0.85, 0],
      ],
    ];
    function score(p, confidence) {
      let x0 = 256,
        x1 = 0,
        y0 = 256,
        y1 = 0,
        area = 0,
        penalty = 0,
        bonus = 0;
      const ymax = (256 * h) / w;
      for (let y = 0; y < ymax; y++)
        for (let x = 0; x < 256; x++) {
          if (p[y * 256 + x] < 0) continue;
          const a = x / 256,
            b = y / ymax;
          if (a < 0.39 || a > 0.86 || b < 0.3 || b > 0.845) {
            penalty++;
            continue;
          }
          if (a > 0.49 && a < 0.74 && b > 0.61 && b < 0.73) bonus++;
          area++;
          x0 = Math.min(x, x0);
          x1 = Math.max(x, x1);
          y0 = Math.min(y, y0);
          y1 = Math.max(y, y1);
        }
      return (
        confidence +
        bonus / 1350 -
        Math.min(1, penalty / 600) -
        Math.abs(area / 43500 - 0.085) * 3 -
        Math.abs(x0 / 256 - 0.435) -
        Math.abs(x1 / 256 - 0.805) -
        Math.abs(y1 / ymax - 0.79) * 2 -
        Math.abs(y0 / ymax - 0.43) * 0.45
      );
    }
    let best = -Infinity,
      mask,
      selection;
    for (const [g, prompts] of groups.entries()) {
      const res = await dec.run({
        ...em,
        input_points: new ort.Tensor(
          "float32",
          Float32Array.from(
            prompts.flatMap(([x, y]) => [x * w * scale, y * h * scale]),
          ),
          [1, 1, prompts.length, 2],
        ),
        input_labels: new ort.Tensor(
          "int64",
          BigInt64Array.from(prompts.map((p) => BigInt(p[2]))),
          [1, 1, prompts.length],
        ),
      });
      for (const [i, conf] of res.iou_scores.data.entries()) {
        const raw = res.pred_masks.data.subarray(i * 65536, (i + 1) * 65536);
        const value = score(raw, conf);
        if (value > best) {
          best = value;
          selection = [g, i];
          mask = Buffer.from(
            raw.map((x) => Math.max(0, Math.min(255, 128 + x * 20))),
          );
        }
      }
    }
    await sharp(mask, { raw: { width: 256, height: 256, channels: 1 } })
      .extract({
        left: 0,
        top: 0,
        width: Math.round((w * scale) / 4),
        height: Math.round((h * scale) / 4),
      })
      .resize(w, h, { fit: "fill" })
      .greyscale()
      .png()
      .toFile("refined/" + id + ".png");
    console.log(id, best, selection);
  }
})();
