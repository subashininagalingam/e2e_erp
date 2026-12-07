(function () {
  "use strict";
  // Mobile drawer: hamburger / bottom "Menu" tab open it; backdrop, close button, Esc, swipe-left or choosing a page close it.
  var sidebar = document.getElementById("sidebar"), body = document.body;
  function drawer(open) { if (!sidebar) return; sidebar.classList.toggle("open", open); body.classList.toggle("drawer-open", open); }
  if (sidebar) {
    ["sidebarToggle", "bottomMenu"].forEach(function (id) { var b = document.getElementById(id); if (b) b.addEventListener("click", function () { drawer(!sidebar.classList.contains("open")); }); });
    ["drawerBackdrop", "drawerClose"].forEach(function (id) { var b = document.getElementById(id); if (b) b.addEventListener("click", function () { drawer(false); }); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") drawer(false); });
    window.addEventListener("resize", function () { if (window.innerWidth >= 992) drawer(false); });
    window.addEventListener("pageshow", function () { drawer(false); });
    var sx = null;
    sidebar.addEventListener("touchstart", function (e) { sx = e.touches[0].clientX; }, { passive: true });
    sidebar.addEventListener("touchend", function (e) { if (sx !== null && sx - e.changedTouches[0].clientX > 70) drawer(false); sx = null; }, { passive: true });
  }
  // Phones: every simple data table becomes one card per row (the column title is shown beside each value).
  // Skipped: tables marked .no-stack, tables with merged header cells, and wide matrices (more than 9 columns) - those scroll sideways.
  window.e2eStackTables = function (root) {
    (root || document).querySelectorAll("table.table:not(.no-stack):not(.table-stack)").forEach(function (t) {
      var hr = t.tHead && t.tHead.rows.length === 1 ? t.tHead.rows[0] : null;
      if (!hr || hr.cells.length > 9 || t.querySelector("th[colspan], th[rowspan], .cal-cell") || t.style.minWidth || t.style.tableLayout) return;
      var labels = Array.prototype.map.call(hr.cells, function (th) { return th.textContent.replace(/\s+/g, " ").trim(); });
      Array.prototype.forEach.call(t.tBodies, function (tb) {
        Array.prototype.forEach.call(tb.rows, function (tr) {
          Array.prototype.forEach.call(tr.cells, function (td, i) {
            if (td.colSpan > 1) { td.classList.add("stack-span"); return; }
            td.setAttribute("data-label", labels[i] || "");
            if (!labels[i] && td.querySelector(".btn, form, button")) td.classList.add("stack-actions");
          });
        });
      });
      t.classList.add("table-stack");
      if (t.parentElement && t.parentElement.classList.contains("table-responsive")) t.parentElement.classList.add("stackable");
    });
  };
  window.e2eStackTables();
  // Toast notifications for Django messages
  document.querySelectorAll(".toast").forEach(function (el) { new bootstrap.Toast(el, { delay: el.classList.contains("text-bg-danger") ? 9000 : 5000 }).show(); });
  // Confirmation dialog for destructive / irreversible actions: <form data-confirm="Are you sure?">
  document.addEventListener("submit", function (e) {
    var f = e.target, msg = f.getAttribute("data-confirm");
    if (msg && !window.confirm(msg)) { e.preventDefault(); return; }
    // loading state + double-submit protection
    var btn = e.submitter || f.querySelector("button[type=submit]");
    if (btn && !f.hasAttribute("data-no-loading")) {
      setTimeout(function () { btn.classList.add("is-loading"); btn.setAttribute("aria-busy", "true"); }, 0);
      f.querySelectorAll("button[type=submit]").forEach(function (b) { if (b !== btn) b.style.pointerEvents = "none"; });
    }
  });
  window.addEventListener("pageshow", function (e) { if (e.persisted) document.querySelectorAll(".is-loading").forEach(function (b) { b.classList.remove("is-loading"); }); });
  // Animations (light touch)
  if (window.AOS) AOS.init({ duration: 350, once: true, disable: window.matchMedia("(prefers-reduced-motion: reduce)").matches });

  // Chart.js helpers: window.e2eChart(id, config)
  var RED = "#c8102e", GREEN = "#1b9e5a", INK = "#3b4658", PAL = ["#1b9e5a", "#c8102e", "#3b82c4", "#e9a23b", "#7c5cc4", "#14a3a3", "#8a8f99", "#d8588a"];
  window.E2E_COLORS = { red: RED, green: GREEN, ink: INK, palette: PAL };
  if (window.Chart) { Chart.defaults.font.family = getComputedStyle(document.body).fontFamily; Chart.defaults.color = "#5b6470"; Chart.defaults.maintainAspectRatio = false; }
  window.e2eChart = function (id, cfg) { var el = document.getElementById(id); if (!el || !window.Chart) return null; return new Chart(el, cfg); };
  window.rupee = function (v) { return "Rs. " + Number(v).toLocaleString("en-IN", { maximumFractionDigits: 0 }); };
})();

/* ---- HR: live work clock (check-in widget + dashboard). base = closed seconds today, since = ISO time of the open session ---- */
(function () {
  function fmt(sec, long) {
    sec = Math.max(0, Math.floor(sec));
    var h = Math.floor(sec / 3600), m = Math.floor(sec % 3600 / 60), s = sec % 60, p = function (n) { return (n < 10 ? "0" : "") + n; };
    return long ? p(h) + ":" + p(m) + ":" + p(s) : h + "h " + p(m) + "m";
  }
  function tick() {
    document.querySelectorAll("[data-att-clock]").forEach(function (el) {
      var base = parseInt(el.getAttribute("data-base") || "0", 10), since = el.getAttribute("data-since");
      var live = since ? (Date.now() - new Date(since).getTime()) / 1000 : 0;
      el.textContent = fmt(base + live, el.hasAttribute("data-long"));
    });
  }
  tick();
  setInterval(tick, 1000);
})();

/* ---- HR: lunch countdown (counts down from the allowed minutes, turns red when over) ---- */
(function () {
  function tick() {
    document.querySelectorAll("[data-lunch-clock]").forEach(function (el) {
      var since = el.getAttribute("data-since"), limit = parseInt(el.getAttribute("data-limit") || "3600", 10);
      if (!since) return;
      var left = limit - (Date.now() - new Date(since).getTime()) / 1000, over = left < 0, a = Math.abs(Math.floor(left));
      var p = function (n) { return (n < 10 ? "0" : "") + n; };
      el.textContent = (over ? "+" : "") + p(Math.floor(a / 60)) + ":" + p(a % 60);
      el.classList.toggle("text-danger", over);
    });
  }
  tick(); setInterval(tick, 1000);
})();

/* ---- Voice-note recorder (MediaRecorder -> fills the voice_note file input). Needs HTTPS or localhost. ---- */
(function () {
  document.querySelectorAll("[data-voice-recorder]").forEach(function (box) {
    var start = box.querySelector("[data-rec-start]"), stop = box.querySelector("[data-rec-stop]"), discard = box.querySelector("[data-rec-discard]"),
        preview = box.querySelector("[data-rec-preview]"), timer = box.querySelector("[data-rec-timer]"), hint = box.querySelector("[data-rec-hint]"),
        input = box.querySelector("input[type=file]"), rec = null, chunks = [], t0 = 0, iv = null, stream = null;
    if (!navigator.mediaDevices || !window.MediaRecorder || !window.isSecureContext) { start.disabled = true; hint.textContent = "Recording is not available here (needs HTTPS/localhost and a modern browser). Choose an audio file below instead."; return; }
    start.addEventListener("click", function () {
      navigator.mediaDevices.getUserMedia({ audio: true }).then(function (s) {
        stream = s; chunks = []; rec = new MediaRecorder(s);
        rec.ondataavailable = function (e) { if (e.data.size) chunks.push(e.data); };
        rec.onstop = function () {
          clearInterval(iv); stream.getTracks().forEach(function (t) { t.stop(); });
          var type = rec.mimeType || "audio/webm", ext = type.indexOf("mp4") > -1 ? "m4a" : type.indexOf("ogg") > -1 ? "ogg" : "webm";
          var file = new File(chunks, "voice-note." + ext, { type: type }), dt = new DataTransfer(); dt.items.add(file); input.files = dt.files;
          preview.src = URL.createObjectURL(file); preview.classList.remove("d-none"); discard.classList.remove("d-none"); stop.classList.add("d-none"); start.classList.remove("d-none");
          hint.textContent = "Voice note ready - it is sent when you save.";
        };
        rec.start(); t0 = Date.now(); start.classList.add("d-none"); stop.classList.remove("d-none"); preview.classList.add("d-none"); hint.textContent = "Recording... (max 5 min)";
        iv = setInterval(function () { var s2 = Math.floor((Date.now() - t0) / 1000); timer.textContent = Math.floor(s2 / 60) + ":" + (s2 % 60 < 10 ? "0" : "") + (s2 % 60); if (s2 >= 300) rec.stop(); }, 500);
      }).catch(function () { hint.textContent = "Microphone permission was denied. Choose an audio file below instead."; });
    });
    stop.addEventListener("click", function () { if (rec && rec.state !== "inactive") rec.stop(); });
    discard.addEventListener("click", function () { input.value = ""; preview.classList.add("d-none"); preview.removeAttribute("src"); discard.classList.add("d-none"); hint.textContent = "Discarded."; });
  });
})();

/* ---- Attendance location: forms marked data-geo send the browser position (lat, lng, accuracy) with check-in / check-out ---- */
(function () {
  document.querySelectorAll("form[data-geo]").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      if (form.dataset.geoDone) return;
      e.preventDefault();
      var btn = form.querySelector("button[type=submit]"), label = btn ? btn.innerHTML : "";
      function go() { form.dataset.geoDone = "1"; if (btn) btn.innerHTML = label; HTMLFormElement.prototype.submit.call(form); }
      if (!navigator.geolocation) { go(); return; }
      if (btn) { btn.disabled = true; btn.innerHTML = "Getting location..."; }
      navigator.geolocation.getCurrentPosition(function (p) {
        form.querySelector("[name=lat]").value = p.coords.latitude; form.querySelector("[name=lng]").value = p.coords.longitude; form.querySelector("[name=acc]").value = p.coords.accuracy; go();
      }, function () { go(); }, { enableHighAccuracy: true, timeout: 15000, maximumAge: 10000 });
    });
  });
  /* live distance to the office on the attendance page */
  var box = document.querySelector("[data-office-distance]");
  if (box && navigator.geolocation) {
    var lat = parseFloat(box.dataset.lat), lng = parseFloat(box.dataset.lng), radius = parseFloat(box.dataset.radius), msg = box.querySelector("[data-office-msg]");
    function hav(a, b, c, d) { var R = 6371000, r = Math.PI / 180, dp = (c - a) * r, dl = (d - b) * r, x = Math.sin(dp / 2) * Math.sin(dp / 2) + Math.cos(a * r) * Math.cos(c * r) * Math.sin(dl / 2) * Math.sin(dl / 2); return 2 * R * Math.asin(Math.sqrt(x)); }
    navigator.geolocation.watchPosition(function (p) {
      var dist = Math.round(hav(p.coords.latitude, p.coords.longitude, lat, lng));
      msg.innerHTML = dist <= radius ? '<span class="text-success">You are inside the office area (' + dist + ' m).</span>' : '<span class="text-danger">You are ' + dist + ' m from the office - check-in works within ' + radius + ' m.</span>';
    }, function () { msg.textContent = "Location unavailable (allow location access; HTTPS is required)."; }, { enableHighAccuracy: true, maximumAge: 15000 });
  }
})();


/* ---- Lunch alerts: while on a lunch break, ask the server for the live used / remaining time (it also records the 45-minute warning once) ---- */
(function () {
  var box = document.getElementById("lunch-alert");
  if (!box) return;
  function poll() {
    fetch(box.getAttribute("data-url"), { credentials: "same-origin" }).then(function (r) { return r.json(); }).then(function (s) {
      if (!s.on_lunch || !s.message) { box.classList.add("d-none"); return; }
      box.textContent = s.message;
      box.className = "alert " + (s.level === "EXCEEDED" ? "alert-danger" : "alert-warning");
    }).catch(function () {});
  }
  poll(); setInterval(poll, 20000);
})();


/* ---- Mobile "native app" buttons: float each form's Save / Submit bar above the bottom tabs, and give a tiny haptic tap ---- */
(function () {
  var mq = window.matchMedia("(max-width: 991.98px)");
  function isBtn(el) { return el.nodeType === 1 && (el.classList.contains("btn") || el.tagName === "BUTTON"); }
  function actionbars() {
    if (!mq.matches) return;
    document.querySelectorAll(".content form[method=post], .content form[method=POST]").forEach(function (form) {
      if (form.dataset.mActionbar || form.closest(".modal, table, .att-widget, .dropdown-menu, .table-stack")) return;
      var fields = form.querySelectorAll("input:not([type=hidden]):not([type=submit]):not([type=checkbox]):not([type=radio]), select, textarea");
      if (fields.length < 2) return;
      var submit = form.querySelector("button[type=submit].btn-primary, button[type=submit].btn-success, input[type=submit].btn-primary, button.btn-primary:not([type])");
      if (!submit) return;
      var bar = submit.parentElement;
      var onlyButtons = bar !== form && Array.prototype.every.call(bar.children, isBtn);
      if (!onlyButtons) {
        if (bar !== form) return;               // buttons mixed with other content: leave as is
        bar = document.createElement("div");
        submit.parentNode.insertBefore(bar, submit);
        bar.appendChild(submit);
      }
      bar.classList.add("m-actionbar");
      form.dataset.mActionbar = "1";
    });
  }
  document.addEventListener("click", function (e) {
    if (mq.matches && navigator.vibrate && e.target.closest && e.target.closest(".btn, .bottom-nav a, .bottom-nav button")) { try { navigator.vibrate(8); } catch (x) {} }
  }, { passive: true });
  actionbars();
  if (mq.addEventListener) mq.addEventListener("change", actionbars);
})();


/* ---- Required-field markers: every required input gets a red * on its label (also usable for conditional fields: e2eReqStar(el, on)) ---- */
(function () {
  function label(el) { return el.id ? document.querySelector('label[for="' + el.id + '"]') : null; }
  window.e2eReqStar = function (el, on) {
    var l = el && label(el); if (!l) return;
    var star = l.querySelector(".req-star, .text-danger");
    if (on && !star) { star = document.createElement("span"); star.className = "req-star text-danger"; star.textContent = " *"; l.appendChild(star); }
    else if (!on && star && star.classList.contains("req-star")) star.remove();
    else if (!on && star && star.textContent.trim() === "*") star.remove();
  };
  document.querySelectorAll("input[required], select[required], textarea[required]").forEach(function (el) {
    if (el.type === "hidden" || el.type === "checkbox" || el.type === "radio") return;
    var l = label(el); if (l && l.textContent.indexOf("*") === -1) window.e2eReqStar(el, true);
  });
})();


/* ---- "My status" forms: the Update button stays disabled until the status or the note actually differs from what is saved ---- */
(function () {
  document.querySelectorAll("form[data-presence-form]").forEach(function (form) {
    var status = form.querySelector("[name=status]"), note = form.querySelector("[name=note]"), btn = form.querySelector("button[type=submit]");
    if (!status || !note || !btn) return;
    var s0 = status.value, n0 = (note.value || "").trim();
    function sync() { btn.disabled = status.value === s0 && (note.value || "").trim() === n0; }
    status.addEventListener("change", sync);
    note.addEventListener("input", sync);
    sync();
  });
})();