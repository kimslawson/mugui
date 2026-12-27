// Fetch the Bubble Bot text fonts (talPrintText's SMALL, MEDIUM and LARGE) for your own use.
//
//   npm install                 # once, in this folder: the Bot SDK
//   node fetch.mjs              # -> ../../bubble/cache/{small,medium,large}.bin
//   python3 decode.py           # -> ../../bubble/bot-*.bdf (add --source for mugtext and the designer)
//
// The Bot SDK asks Bubble's text service for a font file holding the characters of
// a text; asking for every printable ASCII character (codes 33-126) gets each size
// whole. The fonts belong to Bubble (Jeejio): keep what this fetches out of public
// repositories (bubble/ is ignored by git here).
import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const CACHE = join(HERE, '..', '..', 'bubble', 'cache');
const SDK = join(HERE, 'node_modules', '@jeejio-bubble', 'bot', 'devices', 'ext', 'Text2Params.js');

let generateTextBotColorSizeBin;
try {
  ({ generateTextBotColorSizeBin } = await import(pathToFileURL(SDK).href));
} catch {
  console.error('The Bot SDK is missing: run `npm install` in ' + HERE);
  process.exit(1);
}
const CHARSET = Array.from({ length: 94 }, (_, i) => String.fromCharCode(33 + i)).join('');

async function fetchBin(size, text) {
  const r = await generateTextBotColorSizeBin(text, '#ffffff', size);
  const url = r?.result?.binFileUrl;
  if (!url || !url.startsWith('https://depository.jeejio.com/')) throw new Error('unexpected answer: ' + JSON.stringify(r).slice(0, 200));
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status} for ${url}`);
  return Buffer.from(await res.arrayBuffer());
}

mkdirSync(CACHE, { recursive: true });
for (const size of ['SMALL', 'MEDIUM', 'LARGE']) {
  const buf = await fetchBin(size, CHARSET);
  const out = join(CACHE, size.toLowerCase() + '.bin');
  writeFileSync(out, buf);
  console.log(size, buf.length, 'bytes ->', out);
}
