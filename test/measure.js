// Simulate what Web Clipper stores in storage.sync for an imported template (ids included) and
// compute Firefox's quota size: key.len() + JSON(value) in UTF-8 bytes, limit 8192.
const LZ = require('lz-string');
const t = JSON.parse(require('fs').readFileSync(process.argv[2], 'utf8'));
const rid = () => Date.now().toString() + Math.random().toString(36).slice(2, 9);
t.id = rid();
t.properties = t.properties.map(p => ({ id: rid(), name: p.name, value: p.value, type: p.type }));
const c = LZ.compressToUTF16(JSON.stringify(t));
const bytes = ('template_' + t.id).length + Buffer.byteLength(JSON.stringify([c]));
console.log(`compressed ${c.length} chars, quota size ${bytes} / 8192 bytes`);
