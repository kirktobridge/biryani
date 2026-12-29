// Saves the map, with every group open, as the picture in the README: docs/loop-light.svg and
// docs/loop-dark.svg. GitHub can't show the map itself there.
//   node docs/map/export.js
const fs = require("fs"),
  path = require("path"),
  vm = require("vm");
const read = (name) => fs.readFileSync(path.join(__dirname, name), "utf8");

// The same colors as the page. A picture can't follow the reader's theme, so each gets its own.
const css = read("index.html").match(/:root\{color-scheme:light dark;([^}]*)\}/)[1];
const colors = Object.fromEntries([...css.matchAll(/--([\w-]+):([^;]+)/g)].map((m) => [m[1], m[2].trim()]));
const color = (name, dark) => {
  if (!colors[name]) throw new Error(`index.html has no color named ${name}`);
  const pair = colors[name].match(/^light-dark\((.+),(.+)\)$/),
    other = colors[name].match(/^var\(--(.+)\)$/);
  return pair ? pair[dark ? 2 : 1] : other ? color(other[1], dark) : colors[name];
};

const { body, bounds, key } = vm.runInNewContext(
  read("status.js") +
    read("map.js") +
    read("draw.js") +
    `
    const { body, bounds } = compose({});
    let x = bounds.x + bounds.w - 14;
    const key = Object.entries(STATUS).reverse().map(([k, name]) => {
      const label = name + " (" + Object.values(S).filter((s) => s === k).length + ")";
      x -= label.length * 7.4 + 34;
      return icon(x, bounds.y - 26, k) + txt(x + 14, bounds.y - 21, label, 14, 400, "var(--soft)", "start");
    }).join("");
    ({ body, bounds, key })`,
);

const { x, y, w, h } = bounds,
  top = 64;
const svg =
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${x - 8} ${y - top} ${w + 16} ${h + top + 8}" role="img" aria-label="The development loop: ideas go through a check into a backlog, an automatic loop builds and merges them, and feedback becomes new items." font-family="Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif">
<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerUnits="userSpaceOnUse" markerWidth="13" markerHeight="13" orient="auto"><path d="M1 1L9 5L1 9z" fill="var(--line)"/></marker></defs>
<rect x="${x - 8}" y="${y - top}" width="${w + 16}" height="${h + top + 8}" rx="16" fill="var(--bg)"/>
<text x="${x + 8}" y="${y - 18}" font-size="26" font-weight="700" fill="var(--ink)">The development loop</text>
${key}
${body}
</svg>
`
    // Nothing in a picture can be clicked.
    .replace(/<circle class="knob"[^>]*\/><path[^>]*\/>/g, "")
    .replace(/<a class="n"[^>]*>/g, "<g>")
    .replace(/<\/a>/g, "</g>")
    .replace(
      / (class|data-\w+|tabindex|role="button"|aria-expanded|aria-label="[^"]* group")(="[^"]*")?(?=[ >])/g,
      "",
    )
    .replace(/<g (?:role="button" )?aria-label="[^"]*">/g, "<g>")
    .replace(/></g, ">\n<");
for (const theme of ["light", "dark"]) {
  const file = path.join(__dirname, "..", `loop-${theme}.svg`);
  fs.writeFileSync(
    file,
    svg.replace(/var\(--([\w-]+)\)/g, (_, name) => color(name, theme === "dark")),
  );
  console.log(`wrote docs/loop-${theme}.svg`);
}
