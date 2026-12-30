const { readFileSync } = require("node:fs");
const { createCanvas, loadImage } = require(process.argv[2]);

const size = 96;

async function render(source, color) {
  const image = await loadImage(Buffer.from(source, "base64"));
  const canvas = createCanvas(size, size);
  const ctx = canvas.getContext("2d");
  ctx.imageSmoothingQuality = "high";
  const scale = size / Math.max(image.width, image.height);
  const width = image.width * scale;
  const height = image.height * scale;
  ctx.drawImage(image, (size - width) / 2, (size - height) / 2, width, height);
  if (color) {
    ctx.globalCompositeOperation = "source-in";
    ctx.fillStyle = color;
    ctx.fillRect(0, 0, size, size);
  }
  const png = canvas.toBuffer("image/png");
  if (png.length > 32 * 1024) throw new Error(`Sample exceeds 32 KiB (${png.length} bytes)`);
  return `data:image/png;base64,${png.toString("base64")}`;
}

async function renderSample({ light, dark, tint }) {
  const color = tint ? "#ffffff" : null;
  const sample = { light: await render(light, color) };
  if (dark) {
    const alternate = await render(dark, color);
    if (alternate !== sample.light) sample.dark = alternate;
  }
  if (tint) sample.tint = tint;
  return sample.dark || tint ? sample : sample.light;
}

async function main() {
  const sets = [];
  for (const images of JSON.parse(readFileSync(0, "utf8"))) {
    sets.push(await Promise.all(images.map(renderSample)));
  }
  process.stdout.write(JSON.stringify(sets));
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
