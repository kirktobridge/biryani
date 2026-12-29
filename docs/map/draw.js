// How the map looks: words for the key, shapes, and arrows. No clicking here (app.js).
const STATUS = {
  working: "Working, seen for real",
  built: "Built, not seen for real yet",
  planned: "Planned",
  you: "You",
};
const WHO = { script: "Plain script, no usage", claude: "Claude, uses your plan", you: "You" };
const SHAPES = {
  if: "Decision",
  process: "Step",
  io: "Goes in or comes out",
  doc: "Issue or pull request",
  store: "Stored list",
  end: "Start or end",
  wait: "Wait",
  page: "Continues in another diagram",
  grp: "Group",
};
const SIZE = {
  if: [184, 104],
  process: [160, 76],
  io: [168, 76],
  doc: [164, 82],
  store: [160, 88],
  end: [160, 60],
  wait: [156, 64],
  page: [178, 64],
};

/* ---------- Drawing ---------- */
const $ = (i) => document.getElementById(i),
  esc = (s) =>
    String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const shape = (k, x, y, w, h) => {
  const l = x - w / 2,
    r = x + w / 2,
    t = y - h / 2,
    b = y + h / 2;
  if (k === "if") return `M${x} ${t}L${r} ${y}L${x} ${b}L${l} ${y}Z`;
  if (k === "io") return `M${l + 16} ${t}H${r}L${r - 16} ${b}H${l}Z`;
  if (k === "doc")
    return `M${l} ${t}H${r}V${b - 8}C${r - w / 4} ${b - 24} ${l + w / 4} ${b + 10} ${l} ${b - 6}Z`;
  if (k === "store")
    return `M${l} ${t + 10}A${w / 2} 10 0 0 1 ${r} ${t + 10}V${b - 10}A${w / 2} 10 0 0 1 ${l} ${b - 10}Z`;
  if (k === "wait") return `M${l} ${t}H${r - h / 2}A${h / 2} ${h / 2} 0 0 1 ${r - h / 2} ${b}H${l}Z`;
  if (k === "page") return `M${l} ${t}H${r}V${b - 14}L${x} ${b}L${l} ${b - 14}Z`;
  const q = k === "end" ? h / 2 : k === "grp" ? 16 : 5;
  return `M${l + q} ${t}H${r - q}A${q} ${q} 0 0 1 ${r} ${t + q}V${b - q}A${q} ${q} 0 0 1 ${r - q} ${b}H${l + q}A${q} ${q} 0 0 1 ${l} ${b - q}V${t + q}A${q} ${q} 0 0 1 ${l + q} ${t}Z`;
};
const icon = (x, y, k) => {
  const c = `var(--${k}-i)`;
  return (
    {
      working: `<circle cx="${x}" cy="${y}" r="7" fill="${c}"/><path d="M${x - 3} ${y}l2.2 2.3 4-4.6" fill="none" stroke="var(--bg)" stroke-width="1.8"/>`,
      built: `<circle cx="${x}" cy="${y}" r="6" fill="none" stroke="${c}" stroke-width="1.8"/><path d="M${x} ${y - 6}a6 6 0 0 1 0 12z" fill="${c}"/>`,
      planned: `<circle cx="${x}" cy="${y}" r="6" fill="none" stroke="${c}" stroke-width="1.8" stroke-dasharray="2.6 2.1"/>`,
      you: `<circle cx="${x}" cy="${y - 3}" r="3.2" fill="${c}"/><path d="M${x - 6} ${y + 6.5}a6 6 0 0 1 12 0z" fill="${c}"/>`,
      claude: `<path d="M${x} ${y - 7}V${y + 7}M${x - 6} ${y - 3.5}L${x + 6} ${y + 3.5}M${x + 6} ${y - 3.5}L${x - 6} ${y + 3.5}" stroke="${c}" stroke-width="2.2" stroke-linecap="round"/>`,
      script: `<path d="M${x - 6} ${y - 4}l4 4-4 4M${x} ${y + 5}h6" fill="none" stroke="${c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>`,
    }[k] || ""
  );
};
const txt = (x, y, s, z, w, c = "var(--ink)", a = "middle", x2 = "") =>
  `<text x="${x}" y="${y}" font-size="${z}" font-weight="${w}" fill="${c}" text-anchor="${a}" ${x2}>${esc(s)}</text>`;
const PX = 226,
  PY = 138;
const place = (v) =>
  Object.fromEntries(
    Object.entries(v.nodes).map(([id, n]) => {
      const [c, r, k, title, sub, color, detail, file, w, h] = n,
        u = v.px;
      return [
        id,
        {
          id,
          x: u ? c : c * PX,
          y: u ? r : r * PY,
          k,
          title,
          sub,
          color,
          detail,
          file: file || v.file,
          w: w || SIZE[k][0],
          h: h || SIZE[k][1],
          go: v.go?.[id] || (VIEWS[id] && VIEWS[id] !== v ? id : ""),
        },
      ];
    }),
  );
const port = (n, s, o) => {
  const d = n.k === "if";
  if (s === "t" || s === "b")
    return [
      n.x + o,
      n.y +
        (s === "b" ? 1 : -1) *
          (d
            ? (n.h / 2) * (1 - Math.abs(o) / (n.w / 2))
            : n.k === "doc" && s === "b"
              ? n.h / 2 - 7
              : n.h / 2),
    ];
  return [n.x + (s === "r" ? 1 : -1) * (n.k === "io" ? n.w / 2 - 8 : n.w / 2), n.y + o];
};
const route = (N, e) => {
  const [head, label = "", dash] = e.split("|"),
    m = head.match(/^([\w-]+)\.([lrtb])([+-]\d+)?>([\w-]+)\.([lrtb])([+-]\d+)?(?:@(.*))?$/);
  const [, f, fs, fo, t, ts, to, via] = m,
    p = port(N[f], fs, +(fo || 0)),
    q = port(N[t], ts, +(to || 0)),
    pts = [p];
  let [x, y] = p;
  const H = (s) => s === "l" || s === "r";
  const add = (a, b) => {
    x = a;
    y = b;
    pts.push([x, y]);
  };
  if (via)
    for (const c of via.split(",")) {
      const n = +c.slice(1);
      c[0] === "x" ? add(n, y) : c[0] === "c" ? add(n * PX, y) : c[0] === "y" ? add(x, n) : add(x, n * PY);
    }
  else if (H(fs) && H(ts)) add((x + q[0]) / 2, y);
  else if (!H(fs) && !H(ts)) add(x, (y + q[1]) / 2);
  H(ts) ? add(x, q[1]) : add(q[0], y);
  add(...q);
  const o = pts.filter((a, i) => !i || Math.abs(a[0] - pts[i - 1][0]) + Math.abs(a[1] - pts[i - 1][1]) > 0.5);
  return {
    f,
    t,
    pts: o.filter(
      (a, i) =>
        !i ||
        i === o.length - 1 ||
        !((o[i - 1][0] === a[0] && a[0] === o[i + 1][0]) || (o[i - 1][1] === a[1] && a[1] === o[i + 1][1])),
    ),
    label,
    dash,
  };
};
const path = (p) => {
  let d = `M${p[0]}`;
  for (let i = 1; i < p.length - 1; i++) {
    const [a, b, c] = [p[i - 1], p[i], p[i + 1]],
      at = (z) => {
        const n = Math.abs(z[0] - b[0]) + Math.abs(z[1] - b[1]),
          k = Math.min(10, n / 2) / n;
        return [b[0] + (z[0] - b[0]) * k, b[1] + (z[1] - b[1]) * k];
      };
    d += `L${at(a)}Q${b} ${at(c)}`;
  }
  return d + `L${p.at(-1)}`;
};
const edge = (r) => {
  let l = r.label,
    i = 0;
  const line = `<path d="${path(r.pts)}" fill="none" stroke="var(--line)" stroke-width="1.8" marker-end="url(#a)" ${r.dash ? 'stroke-dasharray="6 5"' : ""}/>`;
  const wrap = (x) => `<g class="e" data-f="${r.f}" data-t="${r.t}">${x}</g>`,
    len = (j) => Math.abs(r.pts[j + 1][0] - r.pts[j][0]) + Math.abs(r.pts[j + 1][1] - r.pts[j][1]);
  const how = "~_<".includes(l[0]) ? l[0] : "";
  if (how) l = l.slice(1);
  if (!l) return [wrap(line), "", []];
  if (how === "~") for (let j = 1; j < r.pts.length - 1; j++) if (len(j) > len(i)) i = j;
  if (how === "_") i = r.pts.length - 2;
  const [a, b] = [r.pts[i], r.pts[i + 1]],
    n = len(i),
    mid = how === "~" || how === "_" || n < 90,
    k = mid ? 0.5 : Math.min(0.5, (24 + l.length * 3.4) / n),
    x = a[0] + (b[0] - a[0]) * k,
    y = a[1] + (b[1] - a[1]) * (mid ? 0.5 : 26 / n),
    h = a[1] === b[1],
    W = l.length * 7.2,
    halo = 'paint-order="stroke" stroke="var(--bg)" stroke-width="6" stroke-linejoin="round"',
    left = how === "<";
  const p = h
    ? [x, y - 7, "middle", x - W / 2]
    : left
      ? [a[0] - 8, y + 5, "end", a[0] - 8 - W]
      : [a[0] + 8, y + 5, "start", a[0] + 8];
  return [
    wrap(line),
    txt(p[0], p[1], l, 13, 500, "var(--soft)", p[2], halo),
    [
      [p[3], p[1]],
      [p[3] + W, p[1] - 10],
    ],
  ];
};
const node = (n) => {
  const d = shape(n.k, n.x, n.y, n.w, n.h),
    fill = `var(--${n.color})`,
    st = `var(--${n.color}-l)`,
    dash = n.color === "planned" ? 'stroke-dasharray="6 4"' : "";
  let s =
    n.go && !["page", "grp"].includes(n.k)
      ? `<path d="${d}" transform="translate(6 6)" fill="${fill}" stroke="${st}" stroke-width="1.6"/>`
      : "";
  s += `<path class="m" d="${d}" fill="${fill}" stroke="${st}" stroke-width="1.7" stroke-linejoin="round" ${dash}/>`;
  if (n.k === "store")
    s += `<path d="M${n.x - n.w / 2} ${n.y - n.h / 2 + 10}A${n.w / 2} 10 0 0 0 ${n.x + n.w / 2} ${n.y - n.h / 2 + 10}" fill="none" stroke="${st}" stroke-width="1.7"/>`;
  {
    const T = n.title.split("\n"),
      U = n.sub ? n.sub.split("\n") : [];
    let y =
      n.y +
      (n.k === "store" ? 5 : n.k === "doc" || n.k === "page" ? -5 : 0) -
      (T.length * 18 + U.length * 16) / 2 +
      14;
    for (const q of T) {
      s += txt(n.x, y, q, 15, 600);
      y += 18;
    }
    for (const q of U) {
      s += txt(n.x, y, q, 13, 400, "var(--soft)");
      y += 16;
    }
    if (S[n.id] === n.color || WHO[n.color]) {
      const ix = n.k === "if" ? n.x + n.w / 4 + 6 : n.x + n.w / 2 - 3,
        iy = n.k === "if" ? n.y - n.h / 4 - 6 : n.y - n.h / 2 + 2;
      s += `<circle cx="${ix}" cy="${iy}" r="11" fill="var(--bg)"/>` + icon(ix, iy, n.color);
    }
  }
  const name = esc((n.title + (n.sub ? ", " + n.sub : "")).replace(/\n/g, " "));
  return n.go
    ? `<a class="n" href="#${n.go}" data-n="${n.id}" aria-label="Open ${name}"><g class="s">${s}</g></a>`
    : `<g class="n " data-n="${n.id}" tabindex="0" role="button" aria-label="${name}"><g class="s">${s}</g></g>`;
};
const draw = (v) => {
  const N = place(v),
    R = v.edges.map((e) => route(N, e)),
    xs = [],
    ys = [];
  for (const n of Object.values(N)) {
    xs.push(n.x - n.w / 2, n.x + n.w / 2 + 6);
    ys.push(n.y - n.h / 2 - 10, n.y + n.h / 2 + 6);
  }
  const E = R.map(edge);
  for (const [i, r] of R.entries())
    for (const [x, y] of [...r.pts, ...E[i][2]]) {
      xs.push(x);
      ys.push(y);
    }
  for (const g of v.boxes || []) {
    xs.push(g[0], g[0] + g[2]);
    ys.push(g[1], g[1] + g[3]);
  }
  const x = Math.min(...xs) - 24,
    y = Math.min(...ys) - 20,
    w = Math.max(...xs) + 24 - x,
    h = Math.max(...ys) + 22 - y;
  const G = (v.boxes || [])
    .map(
      ([a, b, c, d, t, s, id, tx]) =>
        `<a class="n" href="#${id}" data-g="${id}" aria-label="Open ${t}"><rect class="m" x="${a}" y="${b}" width="${c}" height="${d}" rx="16" fill="var(--panel)" stroke="var(--rule)"/>${txt(tx || a + 18, b + 28, t, 16, 700, undefined, "start")}${txt((tx || a + 18) + t.length * 9 + 10, b + 28, s, 13, 400, "var(--soft)", "start")}</a>`,
    )
    .join("");
  const body = `${G}${E.map((e) => e[0]).join("")}${Object.values(N)
    .map((n) => node(n))
    .join("")}${E.map((e) => e[1]).join("")}`;
  return {
    N,
    x,
    y,
    w,
    h,
    body,
    svg: `<svg viewBox="${x} ${y} ${w} ${h}" style="min-width:${Math.min(w, v.boxes ? 940 : 620)}px;max-width:${w * 1.15}px" role="group" aria-label="${esc(v.title)}"><defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerUnits="userSpaceOnUse" markerWidth="13" markerHeight="13" orient="auto"><path d="M1 1L9 5L1 9z" fill="var(--line)"/></marker></defs>${body}</svg>`,
  };
};
