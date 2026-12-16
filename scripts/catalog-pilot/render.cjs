// Offline only. Build new catalog derivatives from local RGB originals and
// reviewed per-photo masks. Never write into the original cache.
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const sharp = require("sharp");
const pilot = require("./sources.json");
const digest = (data) => crypto.createHash("sha256").update(data).digest("hex");
const dir = process.argv[2];
const rows = JSON.parse(fs.readFileSync(process.argv[3])).filter(
  (r) => !pilot.some((p) => p.id === r.shoe_id),
);
const choices = JSON.parse(
  fs.readFileSync(path.join(__dirname, "review.json")),
);
const clamp = (x) => Math.max(0, Math.min(1, x));

function mainRegion(alpha, w, h) {
  // Keep the main shoe, not fragments from the second foot or floor.
  const seen = new Uint8Array(alpha.length),
    q = new Int32Array(alpha.length);
  let largest = [];
  for (let i = 0; i < alpha.length; i++) {
    if (seen[i] || alpha[i] < 32) continue;
    let n = 1;
    q[0] = i;
    seen[i] = 1;
    for (let k = 0; k < n; k++) {
      const p = q[k];
      for (const j of [p - w, p + w, p - 1, p + 1]) {
        if (!seen[j] && alpha[j] >= 32) {
          q[n++] = j;
          seen[j] = 1;
        }
      }
    }
    if (n > largest.length) largest = q.slice(0, n);
  }
  seen.fill(0);
  for (const p of largest) seen[p] = 1;
  for (let i = 0; i < alpha.length; i++) if (!seen[i]) alpha[i] = 0;
}
async function mask(data, w, h, blur) {
  const im = sharp(data).extractChannel(0);
  const m = await (blur ? im.blur(blur) : im)
    .raw()
    .toBuffer({ resolveWithObject: true });
  if (m.info.width !== w || m.info.height !== h) throw Error("Mismatched mask");
  return m.data;
}
function whiteMatte(data, w, h, guide, alpha) {
  const n = w * h,
    background = new Uint8Array(n),
    queue = new Int32Array(n);
  const tone = (i) => Math.min(data[4 * i], data[4 * i + 1], data[4 * i + 2]);
  let count = 0;
  function visit(i) {
    if (background[i] || tone(i) < (guide[i] > 120 ? 249 : 247)) return;
    background[i] = 1;
    queue[count++] = i;
  }
  for (let x = 0; x < w; x++) {
    visit(x);
    visit(n - w + x);
  }
  for (let y = 0; y < h; y++) {
    visit(y * w);
    visit(y * w + w - 1);
  }
  function neighbors(i, fn) {
    if (i % w) fn(i - 1);
    if (i % w < w - 1) fn(i + 1);
    if (i >= w) fn(i - w);
    if (i < n - w) fn(i + w);
  }
  for (let j = 0; j < count; j++) neighbors(queue[j], visit);
  // Protect bright connected soles even when the segmentation omitted them.
  const fill = background.map((value) => (value ? 0 : 255));
  const orig = Buffer.from(data);
  for (let i = 0; i < n; i++) {
    if (!fill[i]) continue;
    let edge = false,
      low = 255;
    neighbors(i, (j) => {
      if (!fill[j]) edge = true;
      else low = Math.min(low, orig[j * 4], orig[j * 4 + 1], orig[j * 4 + 2]);
    });
    let a = fill[i] / 255;
    if (edge) {
      const x = i % w,
        y = Math.floor(i / w);
      if (x > 0 && x < w - 1 && y > 0 && y < h - 1) {
        a *= clamp(
          (255 - tone(i)) /
            Math.max(guide[i] < 100 ? 62 : 18, (255 - low) * 0.94),
        );
        if (a > 0 && a < 1)
          for (let c = 0; c < 3; c++)
            data[4 * i + c] = Math.max(0, 255 - (255 - orig[4 * i + c]) / a);
      }
    }
    alpha[i] = Math.round(255 * a);
  }
}

async function render(input, vision, segment, option) {
  const { data, info } = await sharp(input)
    .ensureAlpha()
    .raw()
    .toBuffer({ resolveWithObject: true });
  const { width: w, height: h } = info;
  const guide = await mask(vision, w, h, 0);
  const alpha = new Uint8Array(w * h);
  if (option.path) {
    const svg = Buffer.from(
      `<svg width="${w}" height="${h}" viewBox="0 0 360 240"><path d="${option.path}" fill="white"/></svg>`,
    );
    alpha.set(await sharp(svg).extractChannel(3).raw().toBuffer());
  } else if (segment) {
    const area = await mask(segment, w, h, 1.3);
    for (let i = 0; i < alpha.length; i++) {
      const x = (i % w) / w,
        y = Math.floor(i / w) / h;
      if (x < (option.left ?? 0.375)) continue;
      // The visible side and heel are already separated from the floor
      // by the high-resolution foreground matte. Don't cut through laces.
      const core = x > 0.54 && x < 0.855 && y > 0.58 && y < 0.83;
      const probability = core
        ? 1
        : clamp((area[i] - (option.threshold ?? 120)) / 20 + 0.5);
      alpha[i] = Math.round(
        255 * probability * (option.free ? 1 : clamp(guide[i] / 205)),
      );
    }
    mainRegion(alpha, w, h);
    // Close small interior breaks without inventing any new RGB pixels.
    for (let y = 1; y < h; y++) {
      let last = -1;
      for (let x = 0; x < w; x++) {
        const i = y * w + x;
        if (alpha[i] < 205) continue;
        if (last >= 0 && x - last <= w * 0.035)
          for (let k = last + 1; k < x; k++)
            alpha[y * w + k] = guide[y * w + k];
        last = x;
      }
    }
  } else if (option.flood) {
    whiteMatte(data, w, h, guide, alpha);
  } else {
    // Vision protects white soles and fabric. Recover subpixel coverage only in
    // the boundary band; preserve opaque RGB throughout the shoe interior.
    const soft = await mask(vision, w, h, 2);
    for (let i = 0; i < alpha.length; i++) {
      const p = i * 4;
      let a = clamp((guide[i] - 25) / 213);
      if (!option.scene && soft[i] > 2 && soft[i] < 253) {
        const contrast = 255 - Math.min(data[p], data[p + 1], data[p + 2]);
        if (contrast < 6 && soft[i] < 180) a = 0;
        else if (contrast > 90 && soft[i] > 60)
          a = Math.max(a, clamp((contrast - 80) / 110));
        if (a > 0 && a < 1 && contrast > 18) {
          for (let c = 0; c < 3; c++)
            data[p + c] = Math.max(
              0,
              Math.round(
                255 - (255 - data[p + c]) / Math.max(a, contrast / 255),
              ),
            );
        }
      }
      alpha[i] = Math.round(a * 255);
    }
  }
  for (let i = 0; i < alpha.length; i++)
    data[4 * i + 3] = Math.min(data[4 * i + 3], alpha[i]);
  return sharp(data, { raw: info })
    .trim({ background: "#00000000", threshold: 5, lineArt: true })
    .webp({ lossless: true, effort: 3 })
    .toBuffer();
}
async function run() {
  const cache = path.join(dir, "cut"),
    version = digest(fs.readFileSync(__filename));
  fs.mkdirSync(cache, { recursive: true });
  for (const r of rows.sort((a, b) => Number(b.cached) - Number(a.cached))) {
    const id = r.shoe_id,
      option = choices[id] || {};
    const scene = r.url.includes("/product_primary/");
    const file = path.join(cache, id + ".webp");
    const segmentPath = path.join(dir, option.mask || "refined", id + ".png");
    if (scene && !option.vision && !option.path && !fs.existsSync(segmentPath))
      continue;
    const input = fs.readFileSync(r.path),
      vision = fs.readFileSync(path.join(dir, "masks", id + ".png"));
    const segment =
      scene && !option.vision && !option.path
        ? fs.readFileSync(segmentPath)
        : null;
    const key = digest(
      version +
        digest(input) +
        digest(vision) +
        (segment ? digest(segment) : "") +
        JSON.stringify(option),
    );
    if (
      fs.existsSync(file) &&
      fs.existsSync(file + ".key") &&
      fs.readFileSync(file + ".key", "utf8") === key
    )
      continue;
    const result = await render(input, vision, segment, { scene, ...option });
    fs.writeFileSync(file, result);
    fs.writeFileSync(file + ".key", key);
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
