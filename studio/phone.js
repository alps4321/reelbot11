// Phone-screen reel style: draws one phone screen per shot, animated by the shot's progress k (0..1).
// Shot shapes (script.py checks them): {app: "notes"|"pdf"|"site"|"form"|"news"|"files", ...fields}.
// Everything is generic: no real government or bank pages, no logos other than our own site.
(function () {
  let board = [];
  const app = document.getElementById("app");
  const clamp = (x) => Math.max(0, Math.min(1, x));
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const BRAND = { bg: "#0D121E", accent: "#FFC233" };

  function fileIcon(name) {
    const ext = (String(name).split(".").pop() || "").toUpperCase().slice(0, 4);
    const col = ext === "PDF" ? "#e5484d" : ext === "JPG" || ext === "JPEG" || ext === "PNG" ? "#2f6fed" : ext === "XLSX" ? "#17955a" : "#6b7280";
    return `<div class="ficon" style="background:${col}">${esc(ext || "FILE")}</div>`;
  }
  function chip(name, size, sizeColor) {
    return `<div class="chip">${fileIcon(name)}<span>${esc(name)}</span><span class="size" style="color:${sizeColor || "#222"}">${esc(size || "")}</span></div>`;
  }
  // a tapping finger on every element marked data-tap="a,b", shown between a and b (fractions of the shot)
  function addTaps(k) {
    const base = app.getBoundingClientRect();
    for (const el of app.querySelectorAll("[data-tap]")) {
      const [a, b] = el.dataset.tap.split(",").map(Number);
      if (k < a || k > b) continue;
      const r = el.getBoundingClientRect(), p = clamp((k - a) / (b - a)), s = 0.75 + 0.35 * Math.sin(p * Math.PI);
      const d = document.createElement("div");
      d.className = "tap";
      d.style.cssText = `left:${r.left - base.left + r.width / 2}px;top:${r.top - base.top + r.height / 2}px;` +
        `transform:scale(${s.toFixed(3)});opacity:${(1 - p * 0.6).toFixed(2)}`;
      app.appendChild(d);
    }
  }
  function keyboard(hotChar) {
    const rows = ["qwertyuiop", "asdfghjkl", "zxcvbnm", "1234567890"];
    return `<div class="keyboard">${rows.map((r) => `<div class="krow">${[...r].map((c) =>
      `<div class="key${c === hotChar ? " hot" : ""}">${c}</div>`).join("")}</div>`).join("")}</div>`;
  }
  function browserBar(url) {
    return `<div class="bar"><span class="back">‹</span><div class="url"><span class="lock">🔒</span>${esc(url)}</div></div>`;
  }

  const apps = {
    notes(sh, k) {   // the answer written out, line by line, with the example highlighted
      const lines = sh.lines || [], n = Math.min(lines.length, Math.floor(k * (lines.length + 1.2) * 1.4) + 1);
      const ex = sh.example && k > 0.35 ? `<p>Example: <span class="hl mono">${esc(sh.example)}</span></p>` : "";
      return `<div class="bar"><span class="back">‹</span>Notes</div>
        <div class="note"><h1>${esc(sh.title || "")}</h1>${lines.slice(0, n).map((l) => `<p style="margin:0 0 18px">${esc(l)}</p>`).join("")}${ex}</div>`;
    },
    pdf(sh, k) {     // a locked PDF asking for its password, the password typed, then the result
      const typed = String(sh.typed || ""), n = Math.round(typed.length * clamp((k - 0.08) / 0.5));
      const done = k > 0.72, wrong = done && sh.result === "wrong", opened = done && sh.result !== "wrong";
      const page = `<div style="position:absolute;inset:150px 80px 80px;background:#fff;border-radius:10px;box-shadow:0 4px 20px rgba(0,0,0,.12);padding:70px 60px;filter:${opened ? "none" : "blur(6px)"}">
          ${Array.from({ length: 14 }, (_, i) => `<div style="height:22px;margin:0 0 30px;border-radius:11px;background:#e3e5ea;width:${[92, 70, 84, 60, 88, 76, 50, 90, 66, 80, 58, 86, 72, 40][i]}%"></div>`).join("")}</div>`;
      const top = `<div class="bar"><span class="back">‹</span>${esc(sh.file || "document.pdf")}</div>`;
      if (opened) {
        const toast = `<div style="position:absolute;left:180px;right:180px;bottom:140px;height:110px;border-radius:55px;background:#17955a;color:#fff;display:flex;align-items:center;justify-content:center;font-size:38px;font-weight:700">✓ PDF opened</div>`;
        return top + page + toast;
      }
      const field = `<div class="field" style="border-color:${wrong ? "#d93b45" : "#2f6fed"}">${esc(typed.slice(0, n))}${k < 0.62 && Math.floor(k * 30) % 2 === 0 ? '<span class="caret"></span>' : ""}</div>`;
      const shake = wrong ? `transform:translateX(${(Math.sin(k * 120) * 14 * clamp((0.85 - k) / 0.13)).toFixed(1)}px);` : "";
      const dialog = `<div class="dim"></div><div class="dialog" style="${shake}">
          <div style="font-size:44px;font-weight:700;color:#111">Password required</div>
          <div class="muted" style="font-size:32px;margin-top:10px">${esc(sh.file || "document.pdf")} is protected</div>
          ${field}<div class="err">${wrong ? "Incorrect password" : ""}</div>
          <div style="display:flex;justify-content:flex-end;gap:60px;font-size:38px;font-weight:700;color:#2f6fed;margin-top:16px"><span>Cancel</span><span data-tap="0.6,0.74">Open</span></div></div>`;
      const kb = k < 0.62 ? keyboard(typed[n - 1]) : "";
      return top + page + dialog + kb;
    },
    site(sh, k) {    // our own site doing the job: file in, one tap, smaller/converted file out
      const slug = String(sh.tool || "tool").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
      const hasFile = k > 0.16, working = k > 0.48 && k <= 0.72, done = k > 0.72;
      const prog = working ? `<div style="height:22px;border-radius:11px;background:#e6e7ea;margin-top:34px;overflow:hidden"><div style="height:100%;width:${(100 * clamp((k - 0.48) / 0.24)).toFixed(0)}%;background:${BRAND.accent}"></div></div>` : "";
      const result = done ? `<div style="margin-top:34px">${chip(sh.out_file || sh.file || "file", sh.to || "Ready", "#17955a")}</div>
          <div class="btn" data-tap="0.82,0.96" style="background:#17955a;margin-top:34px">⬇ Download</div>` :
        `<div class="btn" data-tap="0.36,0.5" style="background:${BRAND.bg};color:${BRAND.accent};margin-top:40px">${esc(sh.action || sh.tool || "Start")}</div>`;
      const body = `<div style="padding:50px 56px">
          <div style="font-size:34px;font-weight:700;color:${BRAND.bg}">iLove<span style="color:#e5a400">Documents</span>.ai</div>
          <div style="font-size:64px;font-weight:700;color:#111;line-height:1.15;margin:30px 0 12px">${esc(sh.tool || "")}</div>
          <div class="muted" style="font-size:32px">Free · No sign-up · Works in your browser</div>
          <div class="card" style="margin-top:46px;padding:40px">
            ${hasFile ? chip(sh.file || "file", sh.from || "", "#d93b45") :
              `<div data-tap="0.02,0.16" style="height:230px;border:5px dashed #c9ccd3;border-radius:24px;display:flex;align-items:center;justify-content:center;font-size:38px;color:#7a7f8a">+ Choose file</div>`}
            ${prog}${result}</div></div>`;
      return browserBar(`ilovedocuments.ai/${slug}`) + body;
    },
    form(sh, k) {    // a generic application form: the upload is rejected or accepted
      const done = k > 0.5, err = sh.result !== "ok";
      const msg = done ? `<div style="margin-top:24px;font-size:36px;font-weight:700;color:${err ? "#d93b45" : "#17955a"}">${err ? "✕ " : "✓ "}${esc(sh.message || (err ? "File too large" : "Uploaded"))}</div>` : "";
      return `<div class="bar"><span class="back">‹</span>${esc(sh.title || "Application Form")}</div>
        <div style="padding:46px 56px">
          ${["Full name", "Date of birth", "Mobile number"].map((l) => `<div class="muted" style="font-size:30px;margin:0 0 12px">${l}</div><div style="height:90px;border-radius:16px;background:#fff;border:3px solid #e3e5ea;margin-bottom:34px"></div>`).join("")}
          <div style="font-size:38px;font-weight:700;color:#111;margin:10px 0 20px">${esc(sh.field || "Upload photo")}</div>
          <div class="card" style="padding:30px;border:${done ? `4px solid ${err ? "#d93b45" : "#17955a"}` : "4px solid transparent"}">${chip(sh.file || "photo.jpg", sh.size || "", err ? "#d93b45" : "#17955a")}${msg}</div>
          <div class="btn" data-tap="0.3,0.46" style="background:#2f6fed;margin-top:46px">Upload</div></div>`;
    },
    news(sh, k) {    // the headline we are reacting to, credited to its outlet
      const y = (1 - clamp(k / 0.18)) * 120;
      return `<div class="bar"><span class="back">‹</span>News</div>
        <div class="card" style="margin:60px 46px;padding:56px 50px;transform:translateY(${y.toFixed(0)}px)">
          <div style="font-size:30px;font-weight:700;letter-spacing:2px;color:#2f6fed;text-transform:uppercase">${esc(sh.source || "")}</div>
          <div style="font-size:54px;font-weight:700;line-height:1.25;color:#111;margin:24px 0 28px">${esc(sh.headline || "")}</div>
          <div class="muted" style="font-size:30px">${esc(sh.when || "Today")}</div>
          ${Array.from({ length: 7 }, (_, i) => `<div style="height:20px;border-radius:10px;background:#e3e5ea;margin-top:${i ? 26 : 50}px;width:${[94, 88, 70, 92, 80, 60, 86][i]}%"></div>`).join("")}</div>`;
    },
    files(sh, k) {   // a downloads list; the file in question gets tapped
      const files = (sh.files || []).slice(0, 6), pick = Math.max(0, Math.min(files.length - 1, sh.pick || 0));
      return `<div class="bar"><span class="back">‹</span>Downloads</div><div style="padding:30px 36px">
        ${files.map((f, i) => `<div ${i === pick ? 'data-tap="0.4,0.56" ' : ""}style="margin-bottom:22px;border-radius:22px;${i === pick && k > 0.45 ? "outline:5px solid #2f6fed;" : ""}">${chip(f.name, f.size)}</div>`).join("")}</div>`;
    },
  };

  window.load = (b) => { board = b || []; };
  window.frame = (i, lt, k) => {
    const sh = (board[i] && board[i].phone) || { app: "notes", title: "", lines: [] };
    const draw = apps[sh.app] || apps.notes;
    app.innerHTML = draw(sh, k);
    addTaps(k);
    document.getElementById("clock").textContent = sh.clock || "10:30";
    return true;
  };
  window.ready = true;
})();
