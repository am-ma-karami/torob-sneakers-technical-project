// Offline only. NODE_PATH=.local/image-tools/node_modules node scripts/catalog-pilot/build.cjs .local/pilot-e3de662/source
// Input is the original <id>.jpg, never a similar colorway. No network access.
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const sharp = require("sharp");
const sources = require("./sources.json");
const root = path.resolve(__dirname, "../../frontend");
const output = path.join(root, "public/catalog-pilot");
const digest = (data) => crypto.createHash("sha256").update(data).digest("hex");

// Reviewed in original pixel coordinates. Stop the matte at the outsole
// where photographic shadows touch it. Seed enclosed openings separately.
const trims = {
  40948:
    "M0 271 L70 292 Q120 318 215 319 L254 319 280 317 287 311 324 309 330 313 Q445 323 513 313 L547 301 568 291 600 270",
  38176:
    "M0 190 L15 222 Q27 247 172 245 L202 244 218 237 223 229 Q259 215 284 227 L295 244 Q454 248 494 232 L521 223 536 206 600 180",
  39575:
    "M0 246 Q44 276 109 276 L120 280 206 281 243 277 300 285 383 286 424 278 438 274 512 253 600 214",
  40519:
    "M0 225 L38 226 64 236 Q126 264 163 267 L175 260 186 268 235 269 238 270 286 268 294 261 303 261 311 267 408 262 415 254 430 253 438 258 Q512 242 572 220 L600 209",
  40731:
    "M0 233 L49 251 54 242 60 251 Q144 266 231 250 L234 244 262 237 287 240 289 245 Q340 266 478 254 L500 243 515 244 562 217 600 199",
};
const openings = {
  40948: [[531, 58]],
  40044: [
    [527, 23],
    [260, 44],
  ],
  40397: [
    [552, 75],
    [361, 17],
  ],
  40519: [
    [349, 22],
    [354, 22],
    [343, 22],
    [361, 17],
  ],
  40586: [
    [366, 66],
    [361, 66],
    [369, 69],
  ],
  40731: [
    [312, 51],
    [318, 54],
  ],
  40420: [
    [63, 163],
    [257, 199],
  ],
};
// The only on-foot photo. Trace just the visible foreground shoe; no inpainting.
const brooks =
  "M318 340 Q320 306 335 303 Q359 298 383 279 L390 274 393 268 386 268 Q382 267 385 263 L413 242 Q422 230 434 226 Q449 184 457 185 Q484 190 489 197 L496 232 Q521 241 539 257 L536 231 Q560 229 561 252 L569 292 573 293 576 310 574 316 578 319 Q585 342 570 353 L521 362 Q468 382 431 377 L343 368 Q315 363 318 340Z";

async function cut(id, input) {
  const { data, info } = await sharp(input)
    .ensureAlpha()
    .raw()
    .toBuffer({ resolveWithObject: true });
  const { width: w, height: h } = info;
  const contour = id === 40747 ? brooks : trims[id] && trims[id] + " V0 H0 Z";
  if (contour) {
    const svg = Buffer.from(
      `<svg width="${w}" height="${h}"><path fill="white" d="${contour}"/></svg>`,
    );
    const mask = await sharp(svg).extractChannel(3).raw().toBuffer();
    mask.forEach((v, i) => {
      data[4 * i + 3] = Math.round((data[4 * i + 3] * v) / 255);
    });
  }
  if (id !== 40747) matte(data, w, h, id);
  return sharp(data, { raw: info })
    .trim({ background: "#00000000", threshold: 1, lineArt: true })
    .webp({ lossless: true, effort: 5 })
    .toBuffer();
}

function matte(data, w, h, id) {
  const n = w * h,
    bg = new Uint8Array(n),
    queue = new Int32Array(n);
  let count = 0;
  const tone = (i) => Math.min(data[i * 4], data[i * 4 + 1], data[i * 4 + 2]);
  const dark = [38176, 40044, 40397, 40586, 40731].includes(id);
  // Protect pale areas on Victory and off-white foam on Cloudnova.
  // Subpixel black heel loop. Preserve the JPEG coverage of the thin thread.
  const heelLoop = (i) =>
    id === 40397 && i % w > 535 && i % w < 570 && Math.floor(i / w) < 112;
  function threshold(i) {
    const y = Math.floor(i / w),
      x = i % w;
    if (heelLoop(i)) return 248;
    if (dark) return 220;
    if (id === 40948) return y < 280 ? 218 : 240;
    if (id === 40420) return y < 147 || (x > 540 && y < 158) ? 249 : 219;
    if (id === 40519)
      return y < 138 || x < 64 || (x > 585 && y > 196) ? 218 : 241;
    if (id === 39575) return x < 168 || y > 154 ? 234 : 244;
    return 249;
  }
  const seed = (i) => {
    if (bg[i] || (data[4 * i + 3] && tone(i) < threshold(i))) return;
    bg[i] = 1;
    queue[count++] = i;
  };
  for (let x = 0; x < w; x++) {
    seed(x);
    seed(n - w + x);
  }
  for (let y = 0; y < h; y++) {
    seed(y * w);
    seed(y * w + w - 1);
  }
  for (const [x, y] of openings[id] || []) seed(y * w + x);
  function neighbors(i, fn) {
    if (i % w) fn(i - 1);
    if (i % w < w - 1) fn(i + 1);
    if (i >= w) fn(i - w);
    if (i < n - w) fn(i + w);
  }
  for (let k = 0; k < count; k++) neighbors(queue[k], seed);
  // Reject tiny isolated JPEG flecks outside the silhouette.
  for (let i = 0; i < n; i++)
    if (!bg[i] && !heelLoop(i) && tone(i) > 192) {
      let sides = 0;
      neighbors(i, (j) => {
        sides += bg[j];
      });
      if (sides >= 3) bg[i] = 1;
    }
  // Estimate edge coverage against white using nearby interior contrast.
  // Leave the interior RGB and alpha untouched, including light soles/logos.
  const edge = new Set();
  for (let i = 0; i < n; i++)
    if (bg[i]) {
      data[i * 4 + 3] = 0;
      neighbors(i, (j) => {
        if (!bg[j]) edge.add(j);
      });
    }
  const original = Buffer.from(data);
  for (const i of edge) {
    let low = 255;
    neighbors(i, (j) => {
      if (!bg[j])
        low = Math.min(
          low,
          original[j * 4],
          original[j * 4 + 1],
          original[j * 4 + 2],
        );
    });
    const alpha = Math.min(
      1,
      (255 - tone(i)) /
        Math.max(
          heelLoop(i) ? 220 : 20,
          (255 - threshold(i)) * 3.6,
          (255 - low) * 0.92,
        ),
    );
    if (alpha >= 1) continue;
    data[4 * i + 3] = Math.round(data[4 * i + 3] * alpha);
    for (let c = 0; c < 3; c++)
      data[4 * i + c] = Math.max(
        0,
        Math.round(255 - (255 - original[4 * i + c]) / alpha),
      );
  }
}

async function build() {
  if (
    !process.argv[2] ||
    sources.length !== 10 ||
    new Set(sources.map((s) => s.id)).size !== 10
  )
    throw Error("Expected source directory and ten distinct reviewed IDs");
  fs.mkdirSync(output, { recursive: true });
  const manifest = {};
  const version = digest(fs.readFileSync(__filename));
  for (const { id, source, sha256 } of sources) {
    const input = fs.readFileSync(path.join(process.argv[2], id + ".jpg"));
    if (digest(input) !== sha256) throw Error("Unexpected source for " + id);
    const file = id + "-" + digest(version + sha256).slice(0, 12) + ".webp";
    const dest = path.join(output, file);
    if (!fs.existsSync(dest))
      fs.writeFileSync(dest, await cut(id, input), { flag: "wx" });
    const { width, height, hasAlpha } = await sharp(dest).metadata();
    if (!hasAlpha) throw Error("Opaque derivative " + id);
    manifest[id] = { source, url: "/catalog-pilot/" + file, width, height };
  }
  fs.writeFileSync(
    path.join(root, "src/lib/catalogPilot.json"),
    JSON.stringify(manifest, null, 2) + "\n",
  );
}
build().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
