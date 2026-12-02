// 出图后端（Node）：需要 jpeg-js + pngjs（npm i jpeg-js pngjs）
// 用法: node image_ops.js <outDir> <jobJson>
const fs = require("fs");
const path = require("path");
const jpeg = require("jpeg-js");
const { PNG } = require("pngjs");

const W = 1080, H = 1440;

function decode(p) { return jpeg.decode(fs.readFileSync(p), { useTArray: true }); }

function encode(raw, out, q = 93) {
  const enc = jpeg.encode({ data: Buffer.from(raw.data), width: raw.width, height: raw.height }, q);
  fs.writeFileSync(out, enc.data);
}

// crop_fill：居中裁切填满目标尺寸（与 build_note.py 行为一致）
function cropFill(p, tw, th) {
  const im = decode(p);
  const scale = Math.max(tw / im.width, th / im.height);
  const sw = tw / scale, sh = th / scale;
  const sx = Math.round((im.width - sw) / 2), sy = Math.round((im.height - sh) / 2);
  const out = Buffer.alloc(tw * th * 4);
  const cw = Math.min(tw, sw | 0), ch = Math.min(th, sh | 0);
  for (let y = 0; y < ch; y++) {
    const srcY = sy + y;
    for (let x = 0; x < cw; x++) {
      const srcX = sx + x;
      const si = (srcY * im.width + srcX) * 4, di = (y * tw + x) * 4;
      out[di] = im.data[si]; out[di + 1] = im.data[si + 1]; out[di + 2] = im.data[si + 2]; out[di + 3] = 255;
    }
  }
  return { data: out, width: tw, height: th };
}

function blank(w, h, v) {
  const d = Buffer.alloc(w * h * 4);
  for (let i = 0; i < w * h; i++) { d[i * 4] = v; d[i * 4 + 1] = v; d[i * 4 + 2] = v; d[i * 4 + 3] = 255; }
  return { data: d, width: w, height: h };
}

function paste(dst, src, dx, dy, w, h) {
  for (let y = 0; y < h; y++) {
    const sy = Math.min(src.height - 1, y), dy2 = dy + y;
    if (dy2 < 0 || dy2 >= dst.height) continue;
    for (let x = 0; x < w; x++) {
      const sx = Math.min(src.width - 1, x), dx2 = dx + x;
      if (dx2 < 0 || dx2 >= dst.width) continue;
      const si = (sy * src.width + sx) * 4, di = (dy2 * dst.width + dx2) * 4;
      dst.data[di] = src.data[si]; dst.data[di + 1] = src.data[si + 1];
      dst.data[di + 2] = src.data[si + 2]; dst.data[di + 3] = 255;
    }
  }
}

function ahash(p) {
  const im = decode(p);
  const S = 16, vals = [];
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    const sx = Math.floor(x * im.width / S), sy = Math.floor(y * im.height / S);
    const si = (sy * im.width + sx) * 4;
    vals.push(0.299 * im.data[si] + 0.587 * im.data[si + 1] + 0.114 * im.data[si + 2]);
  }
  const avg = vals.reduce((a, b) => a + b, 0) / vals.length;
  return vals.map(v => (v > avg ? "1" : "0")).join("");
}

function ham(a, b) { let d = 0; for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) d++; return d; }


function escXml(s) {
  return String(s).replace(/[<>&"']/g, function (c) {
    return { "<": "&lt;", ">": "&gt;", "&": "&amp;", "\"": "&quot;", "'": "&apos;" }[c];
  });
}

// 可选：装了 sharp 就用它渲染中文封面文字；没装返回 null（退化成无字封面 + sidecar）
async function renderText(base, lines, sub) {
  let sharp = null;
  try { sharp = require("sharp"); } catch (e) { return null; }
  const W = base.width, H = base.height;
  const size = lines.length >= 3 ? 78 : 88;
  const startY = H - lines.length * (size + 24) - 60;
  const parts = [];
  for (let i = 0; i < lines.length; i++) {
    parts.push("<text x=\"48\" y=\"" + (startY + i * (size + 24) + size) + "\" font-size=\"" + size + "\" font-family=\"Microsoft YaHei, PingFang SC, Noto Sans CJK SC, sans-serif\" font-weight=\"bold\" fill=\"#ffffff\">" + escXml(lines[i]) + "</text>");
  }
  if (sub) {
    parts.push("<text x=\"48\" y=\"" + (H - 52) + "\" font-size=\"34\" fill=\"#ebebeb\" font-family=\"Microsoft YaHei, PingFang SC, Noto Sans CJK SC, sans-serif\">" + escXml(sub) + "</text>");
  }
  const gh = Math.floor(H * 0.52);
  const svg = "<svg width=\"" + W + "\" height=\"" + H + "\">" +
    "<defs><linearGradient id=\"g\" x1=\"0\" y1=\"0\" x2=\"0\" y2=\"1\">" +
    "<stop offset=\"0\" stop-color=\"#000\" stop-opacity=\"0\"/>" +
    "<stop offset=\"1\" stop-color=\"#000\" stop-opacity=\"0.92\"/></linearGradient></defs>" +
    "<rect x=\"0\" y=\"" + (H - gh) + "\" width=\"" + W + "\" height=\"" + gh + "\" fill=\"url(#g)\"/>" +
    parts.join("") + "</svg>";
  const raw = Buffer.alloc(W * H * 4);
  for (let i = 0; i < W * H; i++) {
    raw[i * 4] = base.data[i * 4]; raw[i * 4 + 1] = base.data[i * 4 + 1];
    raw[i * 4 + 2] = base.data[i * 4 + 2]; raw[i * 4 + 3] = 255;
  }
  try {
    const buf = await sharp(raw, { raw: { width: W, height: H, channels: 4 } })
      .composite([{ input: Buffer.from(svg), top: 0, left: 0 }])
      .jpeg({ quality: 93 }).toBuffer();
    return { data: buf, width: W, height: H };
  } catch (e) { return null; }
}
async function main() {
  const outDir = process.argv[2];
  const job = JSON.parse(process.argv[3]);
  fs.mkdirSync(outDir, { recursive: true });
  const srcs = job.src_files;
  const idx = {};
  srcs.forEach((f, i) => { idx[i + 1] = f; });
  const used = [job.cover, ...(job.singles || []), ...(job.collages || []).flatMap(c => c[1])];
  if (used.length !== new Set(used).size) throw new Error("源图被重复使用: " + used.join(", "));

  // 封面：底图 + 底部黑渐变（文字用 PNG 层叠加，见 cover_text）
  const cov = cropFill(idx[job.cover], W, H);
  const gh = Math.floor(H * 0.52);
  for (let y = H - gh; y < H; y++) {
    const t = (y - (H - gh)) / gh;
    const a = Math.round(235 * Math.pow(t, 1.4));
    for (let x = 0; x < W; x++) {
      const di = (y * W + x) * 4;
      cov.data[di] = cov.data[di] * (1 - a / 255) + 0 * (a / 255);
      cov.data[di + 1] = cov.data[di + 1] * (1 - a / 255) + 0 * (a / 255);
      cov.data[di + 2] = cov.data[di + 2] * (1 - a / 255) + 0 * (a / 255);
    }
  }
  const lines = job.cover_lines || [];
  const coverOut = path.join(outDir, "商铺点评笔记_封面.jpg");
  if (lines.length) {
    const rendered = await renderText(cov, lines, job.cover_sub);
    if (rendered) {
      encode(rendered, coverOut);
    } else {
      encode(cov, coverOut);
      fs.writeFileSync(path.join(outDir, "封面文字.txt"), lines.join("\n") + (job.cover_sub ? "\n" + job.cover_sub : ""), "utf8");
    }
  } else {
    encode(cov, coverOut);
  }

  let n = 1;
  for (const s of (job.singles || [])) {
    encode(cropFill(idx[s], W, H), path.join(outDir, `单图_${n}.jpg`)); n++;
  }

  let m = 1;
  for (const c of (job.collages || [])) {
    const nums = c[1], layout = c[0];
    const can = blank(W, H, 255);
    if (layout === "tb2") {
      const half = Math.floor(H / 2);
      paste(can, cropFill(idx[nums[0]], W, half), 0, 0, W, half);
      paste(can, cropFill(idx[nums[1]], W, H - half), 0, half, W, H - half);
    } else if (layout === "t1b2") {
      const th = Math.floor(H / 2), bh = H - th, hw = Math.floor(W / 2);
      paste(can, cropFill(idx[nums[0]], W, th), 0, 0, W, th);
      paste(can, cropFill(idx[nums[1]], hw, bh), 0, th, hw, bh);
      paste(can, cropFill(idx[nums[2]], W - hw, bh), hw, th, W - hw, bh);
    } else if (layout === "t2b1") {
      const th = Math.floor(H / 2), bh = H - th, hw = Math.floor(W / 2);
      paste(can, cropFill(idx[nums[0]], hw, th), 0, 0, hw, th);
      paste(can, cropFill(idx[nums[1]], W - hw, th), hw, 0, W - hw, th);
      paste(can, cropFill(idx[nums[2]], W, bh), 0, th, W, bh);
    } else {
      paste(can, cropFill(idx[nums[0]], W, H), 0, 0, W, H);
    }
    encode(can, path.join(outDir, `mix_${m}.jpg`)); m++;
  }
  console.log(`[OK] 源图 ${srcs.length} 张 -> 成品 ${1 + (job.singles || []).length + (job.collages || []).length} 图`);
}

if (require.main === module) {
  try { main(); }
  catch (e) { console.error("[NG] " + e.message); process.exit(1); }
}

module.exports = { ahash, ham, decode, cropFill, encode };