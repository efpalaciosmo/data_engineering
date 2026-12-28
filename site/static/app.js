// Interactions of the course site. Everything is stored in this browser only (localStorage).
(() => {
  "use strict";
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
  const html = document.documentElement;
  const { root, url, kind } = document.body.dataset;

  const store = {
    get(key, fallback) {
      try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; }
    },
    set(key, value) {
      try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* private mode */ }
    },
  };

  // ----- theme, focus, menu
  $("#theme").addEventListener("click", () => {
    const dark = html.dataset.theme ? html.dataset.theme === "dark" : !matchMedia("(prefers-color-scheme: light)").matches;
    html.dataset.theme = dark ? "light" : "dark";
    try { localStorage.setItem("theme", html.dataset.theme); } catch { /* ignore */ }
  });
  const focusButton = $("#focus");
  const setFocus = (on) => {
    html.classList.toggle("focus", on);
    focusButton.setAttribute("aria-pressed", on);
    try { localStorage.setItem("focus", on ? "1" : "0"); } catch { /* ignore */ }
  };
  focusButton.setAttribute("aria-pressed", html.classList.contains("focus"));
  focusButton.addEventListener("click", () => setFocus(!html.classList.contains("focus")));
  $("#menu").addEventListener("click", () => document.body.classList.toggle("menu-open"));
  $("main").addEventListener("click", () => document.body.classList.remove("menu-open"));
  const current = $('.sidebar a[aria-current="page"]');
  if (current) {
    const bar = $(".sidebar");
    bar.scrollTop = current.offsetTop - bar.offsetTop - bar.clientHeight / 3;
  }

  // ----- copy buttons
  $$("button.copy").forEach((button) => {
    button.addEventListener("click", async () => {
      const code = button.closest("figure, .run").querySelector("code").textContent;
      try {
        await navigator.clipboard.writeText(code);
        button.textContent = "Copied";
      } catch {
        button.textContent = "Select and copy";
      }
      setTimeout(() => { button.textContent = "Copy"; }, 1500);
    });
  });

  // ----- outputs: align numbers, mark NULLs, and hide them on request
  $$(".result table").forEach((table) => {
    const rows = $$("tbody tr", table);
    $$("thead th", table).forEach((th, i) => {
      const cells = rows.map((row) => row.children[i]).filter(Boolean);
      const values = cells.map((c) => c.textContent).filter((v) => v !== "NULL");
      const numeric = values.length > 0 && values.every((v) => /^-?\d+(\.\d+)?(e-?\d+)?$/.test(v));
      cells.forEach((c) => {
        if (c.textContent === "NULL") c.classList.add("null");
        if (numeric) c.classList.add("num-cell");
      });
      if (numeric) th.style.textAlign = "right";
    });
  });

  const predict = $("#predict");
  if (predict) {
    const results = $$(".result");
    const cover = (result) => {
      if (result.classList.contains("covered")) return;
      result.classList.add("covered");
      const reveal = document.createElement("button");
      reveal.type = "button";
      reveal.className = "reveal";
      reveal.textContent = "Show output";
      reveal.addEventListener("click", () => uncover(result));
      result.append(reveal);
    };
    const uncover = (result) => {
      result.classList.remove("covered");
      $(".reveal", result)?.remove();
    };
    const apply = (on) => {
      predict.setAttribute("aria-pressed", on);
      predict.textContent = on ? "Outputs hidden" : "Hide outputs";
      results.forEach(on ? cover : uncover);
    };
    predict.addEventListener("click", () => {
      const on = predict.getAttribute("aria-pressed") !== "true";
      store.set("predict", on);
      apply(on);
    });
    apply(store.get("predict", false));
  }

  // ----- solutions stay closed until asked for
  $$(".gate button").forEach((button) => {
    button.addEventListener("click", () => {
      button.closest(".gate").hidden = true;
      $(".gated").hidden = false;
    });
  });

  // ----- studied lessons and solved exercises
  const done = new Set(store.get("done", []));
  const paintDone = () => {
    $$(".sidebar a[data-url]").forEach((a) => a.classList.toggle("is-done", done.has(a.dataset.url)));
    $$(".count[data-lessons]").forEach((el) => {
      const lessons = el.dataset.lessons.split(" ");
      const n = lessons.filter((l) => done.has(l)).length;
      el.textContent = n ? `${n} of ${lessons.length} lessons studied` : "";
    });
  };
  $$("input[data-done]").forEach((box) => {
    box.checked = done.has(box.dataset.done);
    box.addEventListener("change", () => {
      if (box.checked) done.add(box.dataset.done);
      else done.delete(box.dataset.done);
      store.set("done", [...done]);
      paintDone();
    });
  });
  paintDone();

  // ----- where you left off, and the current week of the plan
  if (kind === "lesson") store.set("last", { url, title: $("h1").textContent });
  const last = store.get("last", null);
  const resume = $("#continue");
  if (resume && last) {
    const a = document.createElement("a");
    a.href = root + last.url;
    a.textContent = last.title;
    resume.append("Continue where you left off: ", a);
    resume.hidden = false;
  }
  const now = new Date();
  const today = [now.getFullYear(), now.getMonth() + 1, now.getDate()].map((n) => String(n).padStart(2, "0")).join("-");
  $$(".plan li[data-start]").forEach((li) => {
    li.classList.toggle("now", li.dataset.start <= today && today <= li.dataset.end);
  });

  // ----- table of contents follows the reading position
  const tocLinks = new Map($$(".toc a").map((a) => [a.hash.slice(1), a]));
  if (tocLinks.size) {
    const targets = [...tocLinks.keys()].map((id) => document.getElementById(id)).filter(Boolean);
    let queued = false;
    const spy = () => {
      queued = false;
      let active = targets[0];
      for (const el of targets) if (el.getBoundingClientRect().top < 120) active = el;
      tocLinks.forEach((a, id) => a.classList.toggle("active", id === active.id));
      const link = tocLinks.get(active.id);
      const box = $(".toc");
      if (link.offsetTop < box.scrollTop || link.offsetTop > box.scrollTop + box.clientHeight - 40) {
        box.scrollTop = link.offsetTop - box.clientHeight / 2;
      }
    };
    addEventListener("scroll", () => {
      if (!queued) { queued = true; requestAnimationFrame(spy); }
    }, { passive: true });
    spy();
  }

  // ----- search
  const dialog = $("#search");
  const input = $("input", dialog);
  const list = $("ul", dialog);
  let selected = 0;
  let index = null;

  const escapeHtml = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const mark = (text, words) => {
    const pattern = words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|");
    return text.split(new RegExp(`(${pattern})`, "i"))
      .map((part, i) => (i % 2 ? `<mark>${escapeHtml(part)}</mark>` : escapeHtml(part))).join("");
  };
  const search = () => {
    const words = input.value.toLowerCase().split(/\s+/).filter(Boolean);
    list.innerHTML = "";
    selected = 0;
    if (!index || !words.length) return;
    const hits = [];
    for (const e of index) {
      const title = `${e.p} ${e.s}`.toLowerCase();
      const body = e.t.toLowerCase();
      let score = 0;
      if (words.every((w) => title.includes(w) || body.includes(w))) {
        for (const w of words) score += (title.includes(w) ? 10 : 0) + Math.min(body.split(w).length - 1, 5);
        hits.push([score, e]);
      }
    }
    hits.sort((a, b) => b[0] - a[0]);
    list.innerHTML = hits.slice(0, 30).map(([, e]) => {
      const at = Math.max(0, e.t.toLowerCase().indexOf(words[0]) - 40);
      const snippet = (at ? "… " : "") + e.t.slice(at, at + 130);
      return `<li><a href="${root}${e.u}"><b>${mark(e.s || e.p, words)}</b>` +
        `<span>${escapeHtml(e.p)}</span><span>${mark(snippet, words)}</span></a></li>`;
    }).join("") || "<li><a>Nothing found.</a></li>";
    select(0);
  };
  const select = (i) => {
    const links = $$("a", list);
    if (!links.length) return;
    selected = (i + links.length) % links.length;
    links.forEach((a, n) => a.classList.toggle("selected", n === selected));
    links[selected].scrollIntoView({ block: "nearest" });
  };
  const openSearch = () => {
    dialog.showModal();
    input.select();
    if (index) return;
    // A script tag, not fetch(), so that search also works when opened from disk.
    const script = document.createElement("script");
    script.src = `${root}assets/search-index.js`;
    script.onload = () => { index = window.SEARCH_INDEX; search(); };
    document.head.append(script);
  };
  $("#search-open").addEventListener("click", openSearch);
  input.addEventListener("input", search);
  list.addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", (e) => { if (e.target === dialog) dialog.close(); });
  dialog.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown") { e.preventDefault(); select(selected + 1); }
    else if (e.key === "ArrowUp") { e.preventDefault(); select(selected - 1); }
    else if (e.key === "Enter") { e.preventDefault(); $$("a[href]", list)[selected]?.click(); }
  });

  // ----- keyboard
  addEventListener("keydown", (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey || dialog.open || e.target.closest("input, textarea")) return;
    if (e.key === "/") { e.preventDefault(); openSearch(); }
    else if (e.key === "f") setFocus(!html.classList.contains("focus"));
    else if (e.key === "[") $('.pager a[rel="prev"]')?.click();
    else if (e.key === "]") $('.pager a[rel="next"]')?.click();
  });
})();
