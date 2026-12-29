// Draws every part of the map in docs/map without a browser, so that a typo can't leave a
// blank page. It doesn't check what the map says: that's what the update-map skill is for.
//   node tests/test_map.js
const fs = require('fs'), path = require('path'), vm = require('vm');
const root = path.join(__dirname, '..');
const read = name => fs.readFileSync(path.join(root, 'docs/map', name), 'utf8');
const problems = vm.runInNewContext(
  read('status.js') + read('map.js') + read('draw.js') + `
  const bad = [];
  for (const [id, v] of Object.entries(VIEWS)) {
    if (!v.nodes) continue;
    try { if (/NaN|undefined/.test(draw(v).svg)) bad.push(id + ': something is missing in a step or arrow'); }
    catch (e) { bad.push(id + ': ' + e.message); }
    for (const [step, to] of Object.entries(v.go || {})) if (!v.nodes[step] || !VIEWS[to]) bad.push(id + ': "' + step + '" leads nowhere');
    for (const [step, n] of Object.entries(v.nodes)) if (n[2] === 'page' && !(v.go || {})[step] && !VIEWS[step]) bad.push(id + ': "' + step + '" leads nowhere');
  }
  const grouped = Object.values(GROUPS).flatMap(g => g.boxes).concat('stuck');
  for (const id of Object.keys(BOXES)) {
    if (!STATUS[S[id]]) bad.push(id + ': no status in status.js');
    if (!grouped.includes(id)) bad.push(id + ': in no group');
    if (id !== 'stuck' && !SPOT[id]) bad.push(id + ': no place in SPOT');
  }
  for (const id of [...Object.keys(S), ...grouped]) if (!BOXES[id]) bad.push(id + ': no such box');
  bad`, {});
console.log(problems.length ? problems.join('\n') : 'The map draws.');
process.exit(problems.length ? 1 : 0);
