// Folding, zooming, tooltips and keys.
const $q = (s, r = document) => r.querySelector(s),
  calm = matchMedia("(prefers-reduced-motion:reduce)"),
  stage = $("stage"),
  world = $("world"),
  tip = $("tip");
const ease = (u) => (u < 0.5 ? 4 * u ** 3 : 1 - (-2 * u + 2) ** 3 / 2),
  mix = (a, b, t) => a + (b - a) * t;
narrow = stage.clientWidth < 600; // changes how wide folded groups are
let folded = Object.fromEntries(IDS.map((g) => [g, false])),
  L,
  N,
  bounds,
  subs = [],
  cam,
  fly = 0,
  moving = false,
  whole = true;

const INNER = {};
for (const id in VIEWS) if (VIEWS[id].nodes) INNER[id] = draw(VIEWS[id]);

const render = () => {
  moving = false;
  const map = compose(folded);
  ({ L, N, bounds } = map);
  subs = [];
  const inner = [];
  for (const n of map.solid)
    if (n.go) {
      const d = INNER[n.go],
        a = n.w * (n.k === "if" ? 0.5 : n.k === "store" ? 0.78 : 0.94),
        b = n.h * (n.k === "if" ? 0.5 : n.k === "store" ? 0.66 : 0.94),
        k = Math.min(a / d.w, b / d.h),
        s = { id: n.go, n, k, x: n.x - (d.w * k) / 2, y: n.y - (d.h * k) / 2, w: d.w * k, h: d.h * k };
      subs.push(s);
      inner.push(
        `<g class="in" data-v="${n.go}" display="none" transform="translate(${s.x - d.x * k} ${s.y - d.y * k}) scale(${k})"><rect x="${d.x}" y="${d.y}" width="${d.w}" height="${d.h}" rx="24" fill="var(--bg)"/>${d.body}</g>`,
      );
    }
  world.innerHTML = map.body + inner.join("");
  for (const s of subs) {
    s.el = $q(`.in[data-v="${s.id}"]`, world);
    s.txt = [...world.querySelectorAll(`:scope>.n[data-n="${s.n.id}"] text`)];
  }
  const all = IDS.every((g) => folded[g]);
  $("fold").textContent = all ? "Open all" : "Fold all";
};

/* ---------- Camera ---------- */
const fit = (r, m = 14) => {
  const W = stage.clientWidth,
    H = stage.clientHeight,
    k = Math.min((W - 2 * m) / r.w, (H - 2 * m) / r.h);
  return { x: r.x + r.w / 2, y: r.y + r.h / 2, k: Math.min(k, 60) };
};
const inside = (s) => cam.x > s.x && cam.x < s.x + s.w && cam.y > s.y && cam.y < s.y + s.h;
const paint = () => {
  const W = stage.clientWidth,
    H = stage.clientHeight;
  world.setAttribute(
    "transform",
    `translate(${W / 2 - cam.x * cam.k} ${H / 2 - cam.y * cam.k}) scale(${cam.k})`,
  );
  if (moving) return;
  let here = "The whole map";
  if (cam.k > fit(bounds).k * 1.1)
    for (const g of IDS) {
      const r = L[g];
      if (inside({ x: r[0], y: r[1], w: r[2], h: r[3] })) here = VIEWS[g].title;
    }
  for (const s of subs) {
    s.t = Math.max(0, Math.min(1, (s.w * cam.k - 190) / 130));
    const vis =
      s.x + s.w > cam.x - W / 2 / cam.k &&
      s.x < cam.x + W / 2 / cam.k &&
      s.y + s.h > cam.y - H / 2 / cam.k &&
      s.y < cam.y + H / 2 / cam.k;
    s.el.setAttribute("display", s.t && vis ? "inline" : "none");
    s.el.setAttribute("opacity", s.t);
    for (const x of s.txt) x.setAttribute("opacity", 1 - s.t);
    if (s.t > 0.5 && inside(s)) here = VIEWS[s.id].title;
  }
  $("here").textContent = here;
};
const clamp = (k) => Math.max(0.15, Math.min(60, k)),
  between = (a, c, e) => {
    const k = a.k * (c.k / a.k) ** e,
      w = Math.abs(Math.log(c.k / a.k)) < 0.05 ? e : (1 / a.k - 1 / k) / (1 / a.k - 1 / c.k);
    return { k, x: mix(a.x, c.x, w), y: mix(a.y, c.y, w) };
  };
const halt = () => {
  cancelAnimationFrame(fly);
  hideTip();
  if (moving) {
    render();
    paint();
  }
};
const run = (ms, f, done) => {
  if (calm.matches) {
    f(1);
    done?.();
    return;
  }
  const t0 = performance.now(),
    tick = (t) => {
      const u = Math.min(1, Math.max(0, (t - t0) / ms));
      f(ease(u));
      if (u < 1) fly = requestAnimationFrame(tick);
      else done?.();
    };
  fly = requestAnimationFrame(tick);
};
const go = (c) => {
  halt();
  whole = false;
  const a = { ...cam };
  run(620, (e) => {
    cam = e === 1 ? c : between(a, c, e);
    paint();
  });
};
const goWhole = () => {
  go(fit(bounds));
  whole = true;
};
const zoomAt = (f, cx, cy) => {
  const r = stage.getBoundingClientRect(),
    dx = cx - r.left - r.width / 2,
    dy = cy - r.top - r.height / 2,
    k = clamp(cam.k * f);
  whole = false;
  cam = { x: cam.x + dx / cam.k - dx / k, y: cam.y + dy / cam.k - dy / k, k };
  paint();
};

// Fold or open groups: the boxes slide to their new places while the camera follows.
const setFold = (next, to) => {
  halt();
  const F0 = folded,
    A = layout(F0),
    a = { ...cam };
  folded = next;
  const Z = layout(next);
  render();
  const target = to?.() || fit(bounds);
  whole = !to;
  if (calm.matches) {
    cam = target;
    return paint();
  }
  moving = true;
  run(
    460,
    (e) => {
      const R = {};
      for (const g in A) R[g] = A[g].map((v, i) => mix(v, Z[g][i], e));
      const out = Math.max(0, 1 - 3 * e),
        inn = Math.max(0, (e - 0.55) / 0.45);
      world.innerHTML =
        IDS.map((g) => {
          const same = F0[g] === next[g],
            f = e < 0.5 ? F0[g] : next[g],
            op = same ? 1 : e < 0.5 ? out : inn;
          return (
            group(g, R[g], f, f ? `<g opacity="${op}">${list(g, R[g])}</g>` : "") +
            (f
              ? ""
              : `<g opacity="${op}">${GROUPS[g].boxes
                  .map((id) => {
                    const [x, y, w, h] = SPOT[id],
                      o = GROUPS[g].at;
                    return node(box(id, x + R[g][0] - o[0], y + R[g][1] - o[1], w, h));
                  })
                  .join("")}</g>`)
          );
        }).join("") + node(box("stuck", R.stuck[0] + 90, R.stuck[1] + 42, 180, 84));
      cam = between(a, target, e);
      paint();
    },
    () => {
      render();
      world.classList.add("fresh");
      setTimeout(() => world.classList.remove("fresh"), 300);
      cam = target;
      paint();
      if (refocus) {
        $q(`.g[data-g="${refocus}"]`, world)?.focus();
        refocus = "";
      }
    },
  );
};
let refocus = "";
const rect = (g) => {
    const r = L[g];
    return { x: r[0], y: r[1], w: r[2], h: r[3] };
  },
  small = () => stage.clientWidth < 700;
const toggle = (g) => {
  const open = folded[g];
  setFold({ ...folded, [g]: !open }, open && small() ? () => fit(rect(g)) : null);
};
const reach = (id) => {
  const g = VIEWS[id]?.nodes ? HOME[id] : id,
    target = () => {
      const s = subs.find((s) => s.id === id);
      return fit(s || rect(id));
    };
  if (folded[g]) setFold({ ...folded, [g]: false }, target);
  else go(target());
};
const visit = () => {
  const h = location.hash.slice(1);
  if (VIEWS[h]) reach(h);
  else if (IDS.some((g) => folded[g]) !== (h === "folded") || h === "folded")
    setFold(Object.fromEntries(IDS.map((g) => [g, h === "folded"])));
  else goWhole();
};
const nav = (h) => {
  if (location.hash === "#" + h) VIEWS[h] ? reach(h) : goWhole();
  else location.hash = h;
};
addEventListener("hashchange", () => {
  if (quiet) {
    quiet = false;
    return;
  }
  visit();
});
let quiet = false;
const setAll = (f) => {
  const h = f ? "#folded" : "#map";
  if (location.hash !== h) {
    quiet = true;
    location.hash = h;
  }
  setFold(Object.fromEntries(IDS.map((g) => [g, f])));
};
const outward = () => {
  const s = subs.find((s) => s.t > 0.5 && inside(s)),
    g = s && HOME[s.id];
  if (g && fit(rect(g)).k > fit(bounds).k * 1.1) go(fit(rect(g)));
  else goWhole();
};

/* ---------- Tooltips ---------- */
let wait = 0,
  still = null;
const hideTip = () => {
  clearTimeout(wait);
  tip.hidden = true;
  document.querySelectorAll(".dim").forEach((e) => e.classList.remove("dim"));
  document.querySelectorAll(".lit").forEach((e) => e.classList.remove("lit"));
};
const about = (el) => {
  const g = el.dataset.g,
    inn = el.closest(".in");
  if (g)
    return {
      title: VIEWS[g].title,
      text: VIEWS[g].intro,
      foot: folded[g] ? "Click to open this group" : "Click to fold this group",
    };
  const v = inn && VIEWS[inn.dataset.v],
    n = (inn ? INNER[inn.dataset.v].N : N)[el.dataset.n],
    x = n.go && VIEWS[n.go];
  if (n.k === "page") return { title: x.title, text: x.intro, foot: "Click to go there" };
  return {
    title: flat(n.title),
    text: n.detail || x?.intro || "",
    foot: (v ? WHO : { ...STATUS, you: WHO.you })[n.color] || "",
    more: x
      ? `Click to zoom in on its ${Object.values(x.nodes).filter((n) => n[5] !== "link").length} steps`
      : "",
    k: n.color,
  };
};
const showTip = (el) => {
  hideTip();
  const a = about(el);
  tip.innerHTML = `<b>${esc(a.title)}</b><p>${esc(a.text)}</p><small>${esc(a.foot)}${a.more ? `<br>${a.more}` : ""}</small>`;
  tip.hidden = false;
  const r = (el.matches(".g:not(.card)") ? $q(".head", el) : $q(".m", el)).getBoundingClientRect(),
    t = tip.getBoundingClientRect(),
    x = Math.min(innerWidth - t.width - 12, Math.max(12, r.left + r.width / 2 - t.width / 2));
  let y = r.bottom + 12;
  if (y + t.height > innerHeight - 8) y = r.top - t.height - 12;
  if (y < 8) y = Math.max(8, innerHeight - t.height - 8);
  tip.style.left = x + "px";
  tip.style.top = y + "px";
  const id = el.dataset.n,
    layer = el.closest(".in") || world;
  if (!id) return;
  const near = new Set([id]);
  layer.classList.add("dim");
  for (const e of layer.querySelectorAll(":scope>.e"))
    if (e.dataset.f === id || e.dataset.t === id) {
      e.classList.add("lit");
      near.add(e.dataset.f);
      near.add(e.dataset.t);
    }
  for (const e of layer.querySelectorAll(":scope>.n[data-n]"))
    if (near.has(e.dataset.n)) e.classList.add("lit");
};
const quietBox = (el) =>
  !el || (el.matches("a") && subs.some((s) => s.n.id === el.dataset.n && s.t > 0.3 && !el.closest(".in")));
stage.addEventListener("pointerover", (e) => {
  if (
    e.pointerType === "touch" ||
    P.size ||
    moving ||
    (still && Math.hypot(still[0] - e.clientX, still[1] - e.clientY) < 4)
  )
    return;
  still = null;
  const el = e.target.closest(".n");
  if (quietBox(el) || (el.matches(".g:not(.card)") && !e.target.closest(".head"))) return hideTip();
  clearTimeout(wait);
  wait = setTimeout(() => showTip(el), tip.hidden ? 140 : 0);
});
stage.addEventListener("pointerleave", hideTip);
stage.addEventListener("focusin", (e) => {
  stage.scrollTo(0, 0);
  const el = e.target.closest(".n");
  if (el && e.target.matches(":focus-visible") && !moving) {
    const r = el.getBoundingClientRect(),
      s = stage.getBoundingClientRect();
    if (r.right < s.left || r.left > s.right || r.bottom < s.top || r.top > s.bottom) {
      const o = el.closest(".in");
      o ? reach(o.dataset.v) : goWhole();
    } else showTip(el);
  }
});
stage.addEventListener("focusout", hideTip);
addEventListener("scroll", hideTip, { passive: true });

/* ---------- Mouse, touch and keys ---------- */
const P = new Map();
let moved = 0;
stage.addEventListener("pointerdown", (e) => {
  if (!moving) halt();
  if (!P.size) moved = 0;
  P.set(e.pointerId, [e.clientX, e.clientY]);
});
addEventListener("pointermove", (e) => {
  const p = P.get(e.pointerId);
  if (!p || moving) return;
  const o = [...P].find(([i]) => i !== e.pointerId)?.[1],
    dx = e.clientX - p[0],
    dy = e.clientY - p[1];
  moved += Math.abs(dx) + Math.abs(dy);
  if (o) {
    cam.x -= dx / 2 / cam.k;
    cam.y -= dy / 2 / cam.k;
    zoomAt(
      Math.hypot(e.clientX - o[0], e.clientY - o[1]) / (Math.hypot(p[0] - o[0], p[1] - o[1]) || 1),
      (e.clientX + o[0]) / 2,
      (e.clientY + o[1]) / 2,
    );
  } else if (moved > 5) {
    whole = false;
    cam.x -= dx / cam.k;
    cam.y -= dy / cam.k;
    paint();
  }
  P.set(e.pointerId, [e.clientX, e.clientY]);
});
for (const k of ["pointerup", "pointercancel"]) addEventListener(k, (e) => P.delete(e.pointerId));
stage.addEventListener("dragstart", (e) => e.preventDefault());
stage.addEventListener(
  "wheel",
  (e) => {
    e.preventDefault();
    if (moving) return;
    halt();
    zoomAt(
      Math.exp(-Math.max(-60, Math.min(60, e.deltaY * (e.deltaMode ? 30 : 1))) * (e.ctrlKey ? 0.012 : 0.005)),
      e.clientX,
      e.clientY,
    );
  },
  { passive: false },
);
stage.addEventListener("click", (e) => {
  const el = e.target.closest(".n");
  if (el) e.preventDefault();
  if (!el || (e.detail && moved > 5) || moving) return;
  if (e.detail) still = [e.clientX, e.clientY];
  if (el.dataset.g) {
    refocus = e.detail ? "" : el.dataset.g;
    return toggle(el.dataset.g);
  }
  const n = (el.closest(".in") ? INNER[el.closest(".in").dataset.v].N : N)[el.dataset.n];
  n.go ? nav(n.go) : showTip(el);
});
$("zin").onclick = () => go({ ...cam, k: clamp(cam.k * 1.8) });
$("zout").onclick = () => go({ ...cam, k: clamp(cam.k / 1.8) });
$("zfit").onclick = () => nav("map");
$("fold").onclick = () => setAll(!IDS.every((g) => folded[g]));
addEventListener("keydown", (e) => {
  const n = e.target.closest?.("g[role=button]");
  if (n && (e.key === "Enter" || e.key === " ")) {
    e.preventDefault();
    n.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true }));
  }
  if (e.key === "Escape") {
    if (!tip.hidden && !subs.some((s) => s.t > 0.5)) hideTip();
    else outward();
  }
});

/* ---------- Keys, and start ---------- */
$("colors").innerHTML = Object.entries({ ...STATUS, you: WHO.you, script: WHO.script, claude: WHO.claude })
  .map(
    ([k, t]) =>
      `<li><svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true">${icon(10, 10, k)}</svg>${t}${STATUS[k] ? ` (${Object.values(S).filter((s) => s === k).length})` : ""}</li>`,
  )
  .join("");
$("shapes").innerHTML = Object.entries(SHAPES)
  .map(
    ([k, t]) =>
      `<li><svg width="40" height="28" viewBox="-2 -2 84 60" aria-hidden="true"><path d="${shape(k, 40, 28, 78, 50)}" fill="var(--script)" stroke="var(--script-l)" stroke-width="3"/></svg>${t}</li>`,
  )
  .join("");
{
  const h = location.hash.slice(1);
  if (h === "folded" || (!h && small())) for (const g of IDS) folded[g] = true;
  if (VIEWS[h]) {
    const g = VIEWS[h].nodes ? HOME[h] : h;
    if (g) folded[g] = false;
  }
  render();
  cam = fit(bounds);
  paint();
  if (VIEWS[h]) reach(h);
}
const sized = new ResizeObserver(() => {
  if (moving) return;
  narrow = stage.clientWidth < 600;
  if (whole) {
    render();
    cam = fit(bounds);
  }
  paint();
});
sized.observe(stage);
