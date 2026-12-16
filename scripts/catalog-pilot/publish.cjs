// Publish only completed, transparent derivatives. Never copy source photographs.
const fs = require("node:fs"),
  path = require("node:path"),
  crypto = require("node:crypto"),
  assert = require("node:assert/strict"),
  sharp = require("sharp");
const pilot = require("./sources.json");
const [work, cache] = process.argv.slice(2);
const rows = JSON.parse(fs.readFileSync(cache));
const root = path.resolve(__dirname, "../../frontend"),
  dest = path.join(root, "public/catalog-studio");
function fingerprint(url) {
  let hash = 14695981039346656037n;
  for (const byte of Buffer.from(url))
    hash = BigInt.asUintN(64, (hash ^ BigInt(byte)) * 1099511628211n);
  return hash.toString(16).padStart(16, "0");
}
async function publish() {
  const manifest = {};
  fs.mkdirSync(dest, { recursive: true });
  for (const { shoe_id: id, url } of rows) {
    assert(Number.isSafeInteger(id) && id > 0 && url);
    const original = pilot.find((p) => p.id === id);
    if (original) {
      assert.equal(original.source, url);
      continue;
    }
    const bytes = fs.readFileSync(path.join(work, "cut", id + ".webp"));
    const { width, height, hasAlpha } = await sharp(bytes).metadata();
    assert(hasAlpha && width > 80 && height > 40, id + " invalid size/alpha");
    const alpha = await sharp(bytes).extractChannel(3).raw().toBuffer();
    const coverage = alpha.reduce((a, b) => a + b, 0) / 255 / alpha.length;
    assert(coverage > 0.15 && coverage < 0.98, id + " coverage " + coverage);
    const digest = crypto
      .createHash("sha256")
      .update(bytes)
      .digest("hex")
      .slice(0, 12);
    const file = path.join(dest, id + "-" + digest + ".webp");
    if (!fs.existsSync(file)) fs.writeFileSync(file, bytes);
    assert(fs.readFileSync(file).equals(bytes));
    manifest[id] = [fingerprint(url), digest, width, height];
  }
  assert.equal(Object.keys(manifest).length + pilot.length, rows.length);
  fs.writeFileSync(
    path.join(root, "src/lib/catalogStudio.json"),
    JSON.stringify(manifest, null, 2) + "\n",
  );
  console.log(
    "Published",
    Object.keys(manifest).length,
    "preserved",
    pilot.length,
  );
}
publish().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
