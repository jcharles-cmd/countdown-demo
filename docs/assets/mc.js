/* DM-1 Mission Control. Subscribes to spacecraft telemetry over MQTT (WebSockets),
   shows each spacecraft's self-reported health, logs events, and sends commands.
   Query options: ?mission=DM1  ?lang=es  ?demo=1  ?broker=wss://host:port/path
   The private broker login is typed in the "Ground link" dialog and kept only in this browser. */
(function () {
  "use strict";

  const Q = new URLSearchParams(location.search);
  const PUBLIC_BROKER = "wss://broker.hivemq.com:8884/mqtt";
  const ROOT = "cdlab/v1";
  const DEMO = Q.get("demo") === "1";
  const MAX_SC = 12;
  const HIST = 90;

  // ------------------------------------------------------------------ language
  const T = {
    en: {
      subtitle: "Countdown Demo Mission", session: "SESSION", startMet: "Start clock", resetMet: "Reset clock",
      mission: "Mission", poll: "GO / NO-GO poll", orbitLink: "Orbit sandbox", fleet: "SPACECRAFT",
      events: "EVENT LOG", export: "Export log (CSV)", pollTitle: "GO / NO-GO poll", close: "Close",
      foot: "Telemetry comes from each spacecraft's own health checks. Add ?demo=1 to the address for a practice run with two simulated spacecraft.",
      link: "Ground link", linkTitle: "Ground link: your private broker",
      linkHelp: "Enter your broker address (EMQX or HiveMQ Cloud) and the ground login. They stay in this browser only.",
      host: "Broker address", user: "Username", pass: "Password", remember: "Remember on this computer",
      connectBtn: "Connect", publicBtn: "Use public test broker", cancel: "Cancel",
      kindPrivate: "PRIVATE", kindPublic: "PUBLIC TEST", linkUp: "Ground link up: {h}", linkAuth: "Broker refused the login for {u}. Check the username and password (both are case-sensitive), then press Ground link.", linkReach: "Can't reach the broker at {h}. Check the address and that the deployment says Running.", linkErr: "Ground link error: {m}", loaded: "Mission Control loaded (build {b}).", already: "Already linked to {h}. Nothing to change.", switching: "Switching the ground link to {h}…", movedAway: "Ground link moved to another Mission Control tab in this browser. Press Ground link here to take it back.", noLib: "Could not load the MQTT library, so the ground link cannot start. Check the internet connection or any content blocker, then reload the page.", trying: "Connecting to {h} (attempt {n})…", lost: "Ground link lost. Retrying…", devOff: "This device went offline.", devOn: "This device is back online.", liveUp: "Linked to {h} for {s}", liveTry: "Trying {h} · attempt {n} · {s} since last try", liveNone: "No broker set. Press Ground link.", liveLast: "Last problem: {m}", liveDemo: "Demo mode: two simulated spacecraft", needHost: "Enter the broker address, username and password.",
      waiting: "Waiting for spacecraft on mission <code>{m}</code>…<br>Set <code>CALLSIGN</code> and <code>MISSION = \"{m}\"</code> in <code>config.py</code>, then press Play in Wokwi or power the FlatSat.",
      netOk: "GROUND NET: UP", netWait: "GROUND NET: CONNECTING", netDown: "GROUND NET: DOWN", netDemo: "GROUND NET: DEMO",
      POWER: "POWER", THERMAL: "THERMAL", ADCS: "ADCS", SUN: "SUN", COMMS: "COMMS",
      GREEN: "GREEN", YELLOW: "YELLOW", RED: "RED", "NO DATA": "NO DATA",
      lit: "SUNLIT", eclipse: "ECLIPSE", aos: "AOS", los: "LOS", pkt: "pkt", ago: "s ago",
      sendQ: "SEND {c}?", sent: "Command {c} sent to {s}", ack: "{s} ACK {c}", nak: "{s} NAK {c}",
      aosEvt: "{s} acquisition of signal (AOS)", losEvt: "{s} loss of signal (LOS)",
      change: "{s} {sub} {a} → {b}", mode: "{s} mode {a} → {b}", autoSafe: "{s} put itself in SAFE mode ({w})",
      sepEvt: "{s} separated from the rocket at {m}", deployEvt: "{s} antenna deployed at {m}", stored: " (stored, played back at AOS)",
      heaterOn: "{s} battery heater ON ({c} °C)", heaterOff: "{s} battery heater OFF ({c} °C)", batt: "BATT", heater: "HEATER",
      pollWho: "FLIGHT polls each position for {s}", go: "GO", nogo: "NO-GO",
      verdictGo: "{s} IS GO", verdictNo: "{s} IS NO-GO — HOLD", none: "No spacecraft yet",
      co: {
        POWER: (v, st) => `<b>FLIGHT, POWER.</b> Battery ${v} volts, ${st}.`,
        THERMAL: (v, st) => `<b>FLIGHT, THERMAL.</b> Air temperature ${v} degrees C, ${st}.`,
        ADCS: (v, st) => `<b>FLIGHT, ADCS.</b> Rotation rate ${v} degrees per second, ${st}.`,
        SUN: (v, st) => `<b>FLIGHT, ADCS.</b> Sun sensor ${v} percent, ${st}.`,
        COMMS: (v, st) => `<b>FLIGHT, COMMS.</b> Signal ${v} dBm, ${st}.`,
      },
    },
    es: {
      subtitle: "Misión de Demostración Cuenta Regresiva", session: "SESIÓN", startMet: "Iniciar reloj", resetMet: "Reiniciar reloj",
      mission: "Misión", poll: "Sondeo GO / NO-GO", orbitLink: "Simulador de órbitas", fleet: "NAVES",
      events: "BITÁCORA DE EVENTOS", export: "Exportar bitácora (CSV)", pollTitle: "Sondeo GO / NO-GO", close: "Cerrar",
      foot: "La telemetría viene de las revisiones de salud de cada nave. Agrega ?demo=1 a la dirección para practicar con dos naves simuladas.",
      link: "Enlace terrestre", linkTitle: "Enlace terrestre: tu bróker privado",
      linkHelp: "Escribe la dirección de tu bróker (EMQX o HiveMQ Cloud) y el usuario de tierra. Se guardan solo en este navegador.",
      host: "Dirección del bróker", user: "Usuario", pass: "Contraseña", remember: "Recordar en esta computadora",
      connectBtn: "Conectar", publicBtn: "Usar bróker público de prueba", cancel: "Cancelar",
      kindPrivate: "PRIVADO", kindPublic: "PRUEBA PÚBLICA", linkUp: "Enlace terrestre activo: {h}", linkAuth: "El bróker rechazó el acceso de {u}. Revisa el usuario y la contraseña (distinguen mayúsculas), luego pulsa Enlace terrestre.", linkReach: "No se puede llegar al bróker en {h}. Revisa la dirección y que el despliegue diga Running.", linkErr: "Error del enlace terrestre: {m}", loaded: "Mission Control cargado (versión {b}).", already: "Ya está enlazado a {h}. No hay nada que cambiar.", switching: "Cambiando el enlace terrestre a {h}…", movedAway: "El enlace terrestre pasó a otra pestaña de Mission Control en este navegador. Pulsa Enlace terrestre aquí para recuperarlo.", noLib: "No se pudo cargar la librería MQTT, así que el enlace terrestre no puede iniciar. Revisa la conexión a internet o cualquier bloqueador de contenido y recarga la página.", trying: "Conectando a {h} (intento {n})…", lost: "Se perdió el enlace terrestre. Reintentando…", devOff: "Este dispositivo se desconectó.", devOn: "Este dispositivo volvió a estar en línea.", liveUp: "Enlazado a {h} desde hace {s}", liveTry: "Intentando {h} · intento {n} · {s} desde el último intento", liveNone: "Sin bróker. Pulsa Enlace terrestre.", liveLast: "Último problema: {m}", liveDemo: "Modo demo: dos naves simuladas", needHost: "Escribe la dirección del bróker, el usuario y la contraseña.",
      waiting: "Esperando naves en la misión <code>{m}</code>…<br>Pon <code>CALLSIGN</code> y <code>MISSION = \"{m}\"</code> en <code>config.py</code>, luego presiona Play en Wokwi o enciende el FlatSat.",
      netOk: "RED TERRESTRE: ACTIVA", netWait: "RED TERRESTRE: CONECTANDO", netDown: "RED TERRESTRE: CAÍDA", netDemo: "RED TERRESTRE: DEMO",
      POWER: "ENERGÍA", THERMAL: "TÉRMICO", ADCS: "ADCS", SUN: "SOL", COMMS: "COMUNIC.",
      GREEN: "VERDE", YELLOW: "AMARILLO", RED: "ROJO", "NO DATA": "SIN DATOS",
      lit: "ILUMINADA", eclipse: "ECLIPSE", aos: "AOS", los: "LOS", pkt: "paq", ago: "s",
      sendQ: "¿ENVIAR {c}?", sent: "Comando {c} enviado a {s}", ack: "{s} ACK {c}", nak: "{s} NAK {c}",
      aosEvt: "{s} adquisición de señal (AOS)", losEvt: "{s} pérdida de señal (LOS)",
      change: "{s} {sub} {a} → {b}", mode: "{s} modo {a} → {b}", autoSafe: "{s} entró sola a modo SEGURO ({w})",
      sepEvt: "{s} se separó del cohete en {m}", deployEvt: "{s} desplegó la antena en {m}", stored: " (guardado, enviado en AOS)",
      heaterOn: "{s} calentador de batería ENCENDIDO ({c} °C)", heaterOff: "{s} calentador de batería APAGADO ({c} °C)", batt: "BAT", heater: "CALENT.",
      pollWho: "FLIGHT sondea cada posición para {s}", go: "GO", nogo: "NO-GO",
      verdictGo: "{s} ESTÁ GO", verdictNo: "{s} ESTÁ NO-GO — ESPERA", none: "Aún no hay naves",
      co: {
        POWER: (v, st) => `<b>FLIGHT, ENERGÍA.</b> Batería ${v} volts, ${st}.`,
        THERMAL: (v, st) => `<b>FLIGHT, TÉRMICO.</b> Temperatura del aire ${v} grados C, ${st}.`,
        ADCS: (v, st) => `<b>FLIGHT, ADCS.</b> Velocidad de giro ${v} grados por segundo, ${st}.`,
        SUN: (v, st) => `<b>FLIGHT, ADCS.</b> Sensor de sol ${v} por ciento, ${st}.`,
        COMMS: (v, st) => `<b>FLIGHT, COMUNICACIONES.</b> Señal ${v} dBm, ${st}.`,
      },
    },
  };
  let lang = (Q.get("lang") || localGet("dm1.lang") || "en") === "es" ? "es" : "en";
  const BUILD = "2026-12-15a";
  const t = (k, vars) => {
    let s = T[lang][k] ?? T.en[k] ?? k;
    if (vars) for (const [a, b] of Object.entries(vars)) s = s.split("{" + a + "}").join(b);
    return s;
  };
  function localGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function localSet(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* ignore */ } }
  function localDel(k) { try { localStorage.removeItem(k); } catch (e) { /* ignore */ } }

  // ------------------------------------------------------------------ ground link (which broker)
  // Order: ?broker= in the address, then the login saved in this browser (or typed this visit), then ask.
  let link = null; // { url, username, password, kind: "private" | "public" }
  function hostToUrl(h) {
    h = h.trim();
    if (/^wss?:\/\//i.test(h)) return { host: h, url: h }; // full WebSocket address (local test brokers)
    h = h.replace(/^(wss?|https?|mqtts?|tls|tcp):\/\//i, "").replace(/\/.*$/, "").replace(/:\d+$/, "");
    // Secure WebSocket port: HiveMQ Cloud uses 8884, EMQX Cloud Serverless (and most others) 8084.
    const port = /\.hivemq\.cloud$/i.test(h) ? 8884 : 8084;
    return { host: h, url: `wss://${h}:${port}/mqtt` };
  }
  function loadLink() {
    if (Q.get("broker")) return { url: Q.get("broker"), kind: Q.get("broker") === PUBLIC_BROKER ? "public" : "private" };
    let saved = null;
    try { saved = JSON.parse(localGet("dm1.link") || sessionStorage.getItem("dm1.link") || "null"); } catch (e) { saved = null; }
    if (saved && saved.kind === "public") return { url: PUBLIC_BROKER, kind: "public" };
    if (saved && saved.host && saved.username) return { ...hostToUrl(saved.host), username: saved.username, password: saved.password, kind: "private" };
    return null;
  }
  function saveLink(obj, remember) {
    const txt = JSON.stringify(obj);
    localDel("dm1.link");
    try { sessionStorage.setItem("dm1.link", txt); } catch (e) { /* ignore */ }
    if (remember) localSet("dm1.link", txt);
  }

  // ------------------------------------------------------------------ state
  const HNAMES = ["GREEN", "YELLOW", "RED", "NO DATA"];
  const SUBS = [
    { key: "POWER", h: "h_pwr", fmt: (p) => num(p.bat_v, 2, " V") },
    { key: "THERMAL", h: "h_thm", fmt: (p) => num(p.air_c, 1, " °C") + (p.rh == null ? "" : "  " + num(p.rh, 0, "%"))
        + (p.bat_c == null ? "" : `  ${t("batt")} ${num(p.bat_c, 0, "°")}`) + (p.heater ? `  ${t("heater")}` : "") },
    { key: "ADCS", h: "h_adcs", fmt: (p) => num(p.rate, 1, " °/s") },
    { key: "SUN", h: null, fmt: (p) => num(p.sun, 0, "%") },
    { key: "COMMS", h: "h_com", fmt: (p) => p.rssi == null ? "LINK" : num(p.rssi, 0, " dBm") },
  ];
  let mission = (Q.get("mission") || "DM1").toUpperCase();
  const fleet = new Map(); // callsign -> {last, rx, hist:{bat_v:[], air_c:[]}, aos, el}
  const events = [];
  let client = null;
  let metStart = null;

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const num = (v, d, u) => (v == null || isNaN(v) ? "--" : Number(v).toFixed(d) + u);
  const utcStr = (d) => d.toISOString().slice(11, 19);
  const metStr = (s) => { s = Math.max(0, Math.floor(s)); const p = (n) => String(n).padStart(2, "0"); return `T+${p(Math.floor(s / 3600))}:${p(Math.floor(s / 60) % 60)}:${p(s % 60)}`; };
  const validCs = (s) => /^[A-Z0-9-]{1,16}$/.test(s);

  // ------------------------------------------------------------------ events
  // key: entries with the same key in a row are merged into one line with a repeat count, so retries stay readable.
  let lastKey = null;
  function log(msg, cls, key) {
    const now = new Date();
    const ul = $("log");
    if (key && key === lastKey && ul.firstChild && events.length) {
      const e = events[0]; e.n = (e.n || 1) + 1; e.utc = now.toISOString(); e.msg = msg;
      const li = ul.firstChild;
      li.querySelector(".t").textContent = utcStr(now) + "Z";
      li.querySelector(".m").textContent = msg;
      li.querySelector(".n").textContent = " ×" + e.n;
      li.classList.remove("flash"); void li.offsetWidth; li.classList.add("flash");
      return;
    }
    lastKey = key || null;
    events.unshift({ utc: now.toISOString(), met: metStart ? metStr((now - metStart) / 1000) : "", msg, cls: cls || "" });
    if (events.length > 400) events.pop();
    const li = document.createElement("li");
    li.className = "flash";
    li.innerHTML = `<span class="t">${utcStr(now)}Z</span> <span class="m ${cls || ""}"></span><span class="n"></span>`;
    li.querySelector(".m").textContent = msg;
    ul.prepend(li);
    while (ul.children.length > 200) ul.lastChild.remove();
  }

  // ------------------------------------------------------------------ telemetry in
  function onTelemetry(cs, p) {
    let sc = fleet.get(cs);
    if (!sc) {
      if (fleet.size >= MAX_SC) return;
      sc = { cs, last: null, rx: 0, hist: { bat_v: [], air_c: [] }, aos: false, el: null };
      fleet.set(cs, sc);
      buildCard(sc);
    }
    const prev = sc.last;
    if (!sc.aos) { sc.aos = true; log(t("aosEvt", { s: cs }), "ok"); }
    if (prev) {
      for (const sub of SUBS) {
        if (!sub.h || prev[sub.h] === p[sub.h]) continue;
        const cls = p[sub.h] === 2 ? "bad" : p[sub.h] === 0 ? "ok" : "warn";
        log(t("change", { s: cs, sub: t(sub.key), a: t(HNAMES[prev[sub.h]] || "?"), b: t(HNAMES[p[sub.h]] || "?") }), cls);
      }
      if (prev.mode !== p.mode) log(t("mode", { s: cs, a: prev.mode, b: p.mode }), p.mode === "SAFE" ? "warn" : "ok");
      if (prev.lit !== p.lit) log(`${cs} ${p.lit ? t("lit") : t("eclipse")}`, "info");
    }
    sc.last = p;
    sc.rx = Date.now();
    for (const k of ["bat_v", "air_c"]) { sc.hist[k].push(p[k]); if (sc.hist[k].length > HIST) sc.hist[k].shift(); }
    render(sc);
  }

  function onEvent(cs, e) {
    if (!fleet.has(cs) && !["AOS", "SEPARATION", "ANTENNA_DEPLOYED"].includes(e.evt)) return;
    const sc = fleet.get(cs);
    if (e.evt === "ACK") log(t("ack", { s: cs, c: e.cmd }), "ok");
    else if (e.evt === "NAK") log(t("nak", { s: cs, c: e.cmd }), "warn");
    else if (e.evt === "AUTO_SAFE") log(t("autoSafe", { s: cs, w: e.why || "" }), "bad");
    else if (e.evt === "SEPARATION") log(t("sepEvt", { s: cs, m: metStr(e.met || 0) }) + (e.stored ? t("stored") : ""), "info");
    else if (e.evt === "ANTENNA_DEPLOYED") log(t("deployEvt", { s: cs, m: metStr(e.met || 0) }) + (e.stored ? t("stored") : ""), "ok");
    else if (e.evt === "HEATER_ON") log(t("heaterOn", { s: cs, c: num(e.bat_c, 0, "") }), "info");
    else if (e.evt === "HEATER_OFF") log(t("heaterOff", { s: cs, c: num(e.bat_c, 0, "") }), "info");
    else if (e.evt === "LOS" && sc) { sc.aos = false; log(t("losEvt", { s: cs }), "bad"); render(sc); }
  }

  // ------------------------------------------------------------------ cards
  function buildCard(sc) {
    $("empty").style.display = "none";
    const el = document.createElement("div");
    el.className = "card";
    el.innerHTML = `
      <div class="card-head">
        <span class="light big s3" data-r="all"></span>
        <span class="callsign"></span>
        <span class="spacer" style="flex:1"></span>
        <span class="pill" data-r="mode"></span>
        <span class="pill" data-r="aos"></span>
      </div>
      <div class="rows">${SUBS.map((s) => `
        <span class="light s3" data-r="l-${s.key}"></span><span class="name" data-r="n-${s.key}"></span>
        <span class="val" data-r="v-${s.key}">--</span><span class="stat" data-r="s-${s.key}"></span>`).join("")}
      </div>
      <div class="sparks">
        <div><label data-r="n2-POWER"></label><canvas class="spark" data-r="sp-bat_v"></canvas></div>
        <div><label data-r="n2-THERMAL"></label><canvas class="spark" data-r="sp-air_c"></canvas></div>
      </div>
      <div class="callout" data-r="callout"></div>
      <div class="cmds">${["PING", "SAFE", "NOMINAL", "LED_TEST"].map((c) => `<button data-cmd="${c}">${c}</button>`).join("")}</div>
      <div class="meta"><span data-r="seq"></span><span data-r="age"></span></div>`;
    el.querySelector(".callsign").textContent = sc.cs;
    el.querySelectorAll("[data-cmd]").forEach((b) => b.addEventListener("click", () => armOrSend(b, sc.cs)));
    sc.el = el;
    sc.coIdx = 0;
    $("grid").appendChild(el);
    render(sc);
  }

  const R = (sc, k) => sc.el.querySelector(`[data-r="${k}"]`);
  const setLight = (el, code) => { el.className = el.className.replace(/\bs(\d|info|dark)\b/g, "").trim() + " s" + code; };

  function render(sc) {
    if (!sc.el) return;
    const p = sc.last || {};
    const stale = !sc.aos || staleFor(sc);
    sc.el.classList.toggle("los", stale);
    setLight(R(sc, "all"), p.h_all ?? 3);
    const aos = R(sc, "aos");
    aos.textContent = stale ? t("los") : t("aos");
    aos.className = "pill " + (stale ? "bad" : "ok");
    const mode = R(sc, "mode");
    mode.textContent = p.mode || "--";
    mode.className = "pill " + (p.mode === "SAFE" ? "warn" : "info");
    for (const s of SUBS) {
      R(sc, "n-" + s.key).textContent = t(s.key);
      R(sc, "v-" + s.key).textContent = sc.last ? s.fmt(p) : "--";
      if (s.h) {
        setLight(R(sc, "l-" + s.key), p[s.h] ?? 3);
        R(sc, "s-" + s.key).textContent = t(HNAMES[p[s.h] ?? 3]);
      } else {
        setLight(R(sc, "l-" + s.key), p.lit ? "info" : "dark");
        R(sc, "s-" + s.key).textContent = p.lit ? t("lit") : t("eclipse");
      }
    }
    R(sc, "n2-POWER").textContent = t("POWER") + " (V)";
    R(sc, "n2-THERMAL").textContent = t("THERMAL") + " (°C)";
    spark(R(sc, "sp-bat_v"), sc.hist.bat_v, "#2fd17a");
    spark(R(sc, "sp-air_c"), sc.hist.air_c, "#f4c542");
    R(sc, "seq").textContent = p.seq ? `${t("pkt")} #${p.seq}  MET ${metStr(p.met || 0)}` : "";
    R(sc, "age").textContent = sc.rx ? `${Math.round((Date.now() - sc.rx) / 1000)}${t("ago")}` : "";
    renderCallout(sc);
  }

  function renderCallout(sc) {
    const p = sc.last;
    if (!p) { R(sc, "callout").innerHTML = ""; return; }
    const s = SUBS[sc.coIdx % SUBS.length];
    const st = s.h ? t(HNAMES[p[s.h] ?? 3]) : (p.lit ? t("lit") : t("eclipse"));
    const v = { POWER: num(p.bat_v, 1, ""), THERMAL: num(p.air_c, 0, ""), ADCS: num(p.rate, 0, ""), SUN: num(p.sun, 0, ""), COMMS: p.rssi == null ? "--" : String(p.rssi) }[s.key];
    R(sc, "callout").innerHTML = T[lang].co[s.key](esc(v), esc(st));
  }

  function staleFor(sc) {
    const period = sc.last && sc.last.mode === "SAFE" ? 5 : 1;
    return Date.now() - sc.rx > period * 3500;
  }

  function spark(cv, data, color) {
    const w = cv.clientWidth || 140, h = cv.clientHeight || 34, dpr = window.devicePixelRatio || 1;
    if (cv.width !== w * dpr) { cv.width = w * dpr; cv.height = h * dpr; }
    const g = cv.getContext("2d");
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, w, h);
    const vals = data.filter((v) => v != null);
    if (vals.length < 2) return;
    let lo = Math.min(...vals), hi = Math.max(...vals);
    if (hi - lo < 0.5) { const m = (hi + lo) / 2; lo = m - 0.25; hi = m + 0.25; }
    g.strokeStyle = color; g.lineWidth = 1.6; g.beginPath();
    let first = true;
    data.forEach((v, i) => {
      if (v == null) { first = true; return; }
      const x = (i / (Math.max(data.length, 30) - 1)) * w, y = h - 3 - ((v - lo) / (hi - lo)) * (h - 6);
      if (first) { g.moveTo(x, y); first = false; } else g.lineTo(x, y);
    });
    g.stroke();
  }

  // ------------------------------------------------------------------ commands
  function armOrSend(btn, cs) {
    const c = btn.dataset.cmd;
    if (btn.classList.contains("armed")) {
      clearTimeout(btn._t);
      btn.classList.remove("armed");
      btn.textContent = c;
      sendCommand(cs, c);
      return;
    }
    btn.classList.add("armed");
    btn.textContent = t("sendQ", { c });
    btn._t = setTimeout(() => { btn.classList.remove("armed"); btn.textContent = c; }, 3000);
  }

  function sendCommand(cs, c) {
    log(t("sent", { c, s: cs }), "info");
    if (DEMO) { demoCommand(cs, c); return; }
    if (client && client.connected) client.publish(`${ROOT}/${mission}/${cs}/cmd`, c);
  }

  // ------------------------------------------------------------------ live link status (updates every second)
  const live = { host: "", attempts: 0, lastTry: null, upSince: null, problem: "" };

  // One ground link per browser: the tab that connects last keeps it; other Mission Control tabs let go.
  const TAB_ID = Math.random().toString(16).slice(2);
  let tabs = null;
  try { tabs = new BroadcastChannel("dm1-mission-control"); } catch (e) { tabs = null; }
  function dropLink() {
    if (!client) return;
    const c = client; client = null; subscribed = null;
    try { c.end(true); } catch (e) { /* ignore */ }
  }
  if (tabs) tabs.onmessage = (ev) => {
    if (!ev.data || ev.data.type !== "claim" || ev.data.id === TAB_ID || DEMO || !client) return;
    dropLink();
    Object.assign(live, { upSince: null, lastTry: null, problem: t("movedAway") });
    setNet("netDown", "bad"); log(t("movedAway"), "warn", "moved"); renderLive();
  };
  const sameLink = (a, b) => !!a && !!b && a.url === b.url && (a.username || "") === (b.username || "") && (a.password || "") === (b.password || "");
  // Connect only if the link changed or is down; otherwise keep the one that works.
  function useLink(next) {
    let h = next.url; try { h = new URL(next.url).hostname; } catch (e) { /* keep url */ }
    if (client && client.connected && sameLink(link, next)) { link = next; log(t("already", { h }), "ok", "already"); return; }
    if (client && client.connected) log(t("switching", { h }), "info");
    link = next; connect();
  }
  const ago = (ms) => { const s = Math.max(0, Math.round(ms / 1000)); return s < 60 ? s + " s" : Math.floor(s / 60) + " min " + (s % 60) + " s"; };
  function renderLive() {
    const el = $("linkLive"); if (!el) return;
    let main;
    if (DEMO) main = t("liveDemo");
    else if (!window.mqtt) main = "";
    else if (!link && !live.host) main = t("liveNone");
    else if (live.upSince) main = t("liveUp", { h: live.host, s: ago(Date.now() - live.upSince) });
    else if (live.lastTry) main = t("liveTry", { h: live.host, n: live.attempts, s: ago(Date.now() - live.lastTry) });
    else main = "";
    el.querySelector(".lv-main").textContent = main;
    el.querySelector(".lv-prob").textContent = live.problem && !live.upSince ? t("liveLast", { m: live.problem }) : "";
    el.className = "live " + (live.upSince || DEMO ? "ok" : live.problem ? "bad" : "warn");
  }
  setInterval(renderLive, 1000);
  window.addEventListener("offline", () => log(t("devOff"), "warn", "dev"));
  window.addEventListener("online", () => log(t("devOn"), "ok", "dev"));

  // ------------------------------------------------------------------ MQTT
  function connect() {
    if (DEMO) { setNet("netDemo", "info"); startDemo(); return; }
    if (!window.mqtt) { setNet("netDown", "bad"); live.problem = t("noLib"); log(t("noLib"), "bad", "nolib"); return; }
    if (!link) link = loadLink();
    if (!link) { setNet("netDown", "bad"); openLink(); return; }
    dropLink(); // never two links from one page
    if (tabs) try { tabs.postMessage({ type: "claim", id: TAB_ID }); } catch (e) { /* ignore */ }
    setNet("netWait", "warn");
    const opts = { clientId: "dm1-mc-" + Math.random().toString(16).slice(2, 10), clean: true, reconnectPeriod: 3000, connectTimeout: 10000 };
    if (link.username) { opts.username = link.username; opts.password = link.password || ""; }
    let host = link.url; try { host = new URL(link.url).hostname; } catch (e) { /* keep url */ }
    let up = false, errored = false;
    Object.assign(live, { host, attempts: 1, lastTry: Date.now(), upSince: null, problem: "" });
    const problem = (k, v, key) => { const m = t(k, v); live.problem = m; errored = true; log(m, "bad", key); };
    log(t("trying", { h: host, n: 1 }), "info", "try");
    const c = client = window.mqtt.connect(link.url, opts);
    c.on("connect", () => { up = true; live.upSince = Date.now(); live.problem = ""; setNet("netOk", "ok"); log(t("linkUp", { h: host }), "ok", "up"); subscribe(); });
    c.on("reconnect", () => {
      if (client !== c) return;
      live.attempts++; live.lastTry = Date.now(); errored = false;
      setNet("netWait", "warn"); // retries show in the live strip; repeated problems merge into one log line (×N)
    });
    c.on("offline", () => { if (client !== c) return; live.upSince = null; setNet("netDown", "bad"); if (up) { up = false; log(t("lost"), "warn", "lost"); } });
    c.on("close", () => { if (client === c && !up && !errored) problem("linkReach", { h: host }, "reach"); });
    c.on("error", (e) => {
      if (client !== c) return;
      setNet("netDown", "bad");
      const m = String((e && (e.message || e.code)) || e);
      if (/not authori|bad user|bad username|code 4|code 5|\b13[45]\b/i.test(m)) {
        problem("linkAuth", { u: opts.username || "" }, "auth");
        live.lastTry = null;
        try { c.end(true); } catch (x) { /* ignore */ }
      } else if (/ENOTFOUND|getaddrinfo|failed|websocket|timeout/i.test(m)) problem("linkReach", { h: host }, "reach");
      else problem("linkErr", { m }, "err:" + m);
    });
    c.on("message", (topic, buf) => {
      const parts = topic.split("/"); // cdlab/v1/<mission>/<cs>/<kind>
      if (parts.length !== 5 || parts[2] !== mission) return;
      const cs = parts[3];
      if (!validCs(cs)) return;
      let msg;
      try { msg = JSON.parse(buf.toString()); } catch (e) { return; }
      if (typeof msg !== "object" || msg === null) return;
      if (parts[4] === "tlm") onTelemetry(cs, msg);
      else if (parts[4] === "evt") onEvent(cs, msg);
    });
  }
  let subscribed = null;
  function subscribe() {
    if (!client || !client.connected) return;
    if (subscribed) client.unsubscribe([`${ROOT}/${subscribed}/+/tlm`, `${ROOT}/${subscribed}/+/evt`]);
    client.subscribe([`${ROOT}/${mission}/+/tlm`, `${ROOT}/${mission}/+/evt`]);
    subscribed = mission;
  }
  function setNet(k, cls) {
    const n = $("net"); n.dataset.k = k; n.dataset.cls = cls;
    const kind = !DEMO && link ? " · " + t(link.kind === "public" ? "kindPublic" : "kindPrivate") : "";
    n.textContent = t(k) + kind; n.className = "pill " + (link && link.kind === "public" && cls === "ok" ? "warn" : cls);
  }

  // ------------------------------------------------------------------ ground link dialog
  function openLink() {
    if (DEMO) return;
    let saved = null;
    try { saved = JSON.parse(localGet("dm1.link") || sessionStorage.getItem("dm1.link") || "null"); } catch (e) { saved = null; }
    $("lkHost").value = (saved && saved.host) || "";
    $("lkUser").value = (saved && saved.username) || "dm1-ground";
    $("lkPass").value = (saved && saved.password) || "";
    $("lkRemember").checked = !!localGet("dm1.link");
    $("lkMsg").textContent = "";
    $("linkOverlay").classList.add("show");
  }
  function closeLink() { $("linkOverlay").classList.remove("show"); }
  $("linkBtn").addEventListener("click", openLink);
  $("lkCancel").addEventListener("click", closeLink);
  $("lkPublic").addEventListener("click", () => {
    saveLink({ kind: "public" }, $("lkRemember").checked);
    closeLink(); useLink({ url: PUBLIC_BROKER, kind: "public" });
  });
  $("lkConnect").addEventListener("click", () => {
    const host = $("lkHost").value.trim(), username = $("lkUser").value.trim(), password = $("lkPass").value;
    if (!host || !username || !password) { $("lkMsg").textContent = t("needHost"); return; }
    const h = hostToUrl(host);
    saveLink({ kind: "private", host: h.host, username, password }, $("lkRemember").checked);
    closeLink(); useLink({ url: h.url, username, password, kind: "private" });
  });

  // ------------------------------------------------------------------ demo mode (no broker)
  const demo = {};
  function startDemo() {
    for (const cs of ["HALCON-1", "NOVA-7"]) demo[cs] = { seq: 0, t0: Date.now(), mode: "NOMINAL", bat: 4.85, red: 0 };
    setInterval(() => {
      for (const [cs, d] of Object.entries(demo)) {
        const period = d.mode === "SAFE" ? 5 : 1;
        if (d.next && Date.now() < d.next) continue;
        d.next = Date.now() + period * 1000;
        d.seq++;
        const s = (Date.now() - d.t0) / 1000;
        if (cs === "NOVA-7" && s > 40 && s < 70) d.bat = Math.max(4.0, d.bat - 0.04); else d.bat += (4.85 - d.bat) * 0.1;
        const p = { sc: cs, seq: d.seq, met: s, mode: d.mode, bat_v: +(d.bat + (Math.random() - .5) * .02).toFixed(2),
          air_c: +(24 + Math.sin(s / 30) * 1.5 + (cs === "HALCON-1" ? 0.8 : 0)).toFixed(1), rh: 40,
          rate: +(cs === "HALCON-1" && s > 20 && s < 30 ? 35 + Math.random() * 5 : Math.random() * 0.6).toFixed(1),
          sun: Math.round(50 + 45 * Math.sin(s / 15)), rssi: -50 - Math.round(Math.random() * 6), mem: 150000 };
        p.lit = p.sun >= 40 ? 1 : 0;
        const chk = (v, a, b, c, e) => (v < a || v > e ? 2 : v < b || v > c ? 1 : 0);
        p.h_pwr = chk(p.bat_v, 4.3, 4.6, 5.6, 6.0); p.h_thm = chk(p.air_c, -10, 0, 40, 50);
        p.h_adcs = chk(p.rate, -1, -1, 10, 30); p.h_com = chk(p.rssi, -85, -70, 0, 10);
        p.h_all = Math.max(p.h_pwr, p.h_thm, p.h_adcs, p.h_com);
        d.red = p.h_pwr === 2 ? d.red + 1 : 0;
        if (d.mode === "NOMINAL" && d.red >= 5) { d.mode = "SAFE"; p.mode = "SAFE"; onEvent(cs, { evt: "AUTO_SAFE", why: "POWER red" }); }
        onTelemetry(cs, p);
      }
    }, 250);
  }
  function demoCommand(cs, c) {
    const d = demo[cs]; if (!d) return;
    setTimeout(() => {
      if (c === "SAFE") d.mode = "SAFE";
      if (c === "NOMINAL") { d.mode = "NOMINAL"; d.red = 0; }
      onEvent(cs, { evt: "ACK", cmd: c });
    }, 400);
  }

  // ------------------------------------------------------------------ poll
  function openPoll() {
    const pick = $("pollPick");
    pick.innerHTML = "";
    for (const cs of fleet.keys()) { const o = document.createElement("option"); o.value = o.textContent = cs; pick.appendChild(o); }
    $("overlay").classList.add("show");
    drawPoll();
  }
  function drawPoll() {
    const cs = $("pollPick").value;
    const sc = fleet.get(cs);
    if (!sc || !sc.last) { $("pollWho").textContent = t("none"); $("pollRows").innerHTML = ""; $("pollVerdict").textContent = ""; return; }
    $("pollWho").textContent = t("pollWho", { s: cs });
    const p = sc.last;
    let allGo = !staleFor(sc);
    $("pollRows").innerHTML = SUBS.filter((s) => s.h).map((s) => {
      const h = p[s.h] ?? 3; const go = h === 0 || h === 1; if (!go) allGo = false;
      return `<div class="row"><span class="light s${h}"></span>${esc(t(s.key))}<span class="go ${go ? "go-y" : "go-n"}">${go ? t("go") : t("nogo")}</span></div>`;
    }).join("");
    const v = $("pollVerdict");
    v.textContent = allGo ? t("verdictGo", { s: cs }) : t("verdictNo", { s: cs });
    v.className = "verdict " + (allGo ? "go-y" : "go-n");
  }

  // ------------------------------------------------------------------ UI wiring
  function applyLang() {
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
    $("metBtn").textContent = metStart ? t("resetMet") : t("startMet");
    $("langBtn").textContent = lang === "en" ? "ES" : "EN";
    const n = $("net"); if (n.dataset.k) setNet(n.dataset.k, n.dataset.cls || "warn");
    $("empty").innerHTML = t("waiting", { m: esc(mission) });
    fleet.forEach(render);
  }
  $("langBtn").addEventListener("click", () => { lang = lang === "en" ? "es" : "en"; localSet("dm1.lang", lang); applyLang(); });
  $("metBtn").addEventListener("click", () => { metStart = metStart ? null : new Date(); applyLang(); });
  $("mission").value = mission;
  $("mission").addEventListener("change", (e) => {
    const m = e.target.value.toUpperCase().replace(/[^A-Z0-9-]/g, "").slice(0, 12) || "DM1";
    e.target.value = m; mission = m;
    fleet.forEach((sc) => sc.el && sc.el.remove()); fleet.clear();
    $("empty").style.display = "";
    applyLang(); subscribe();
  });
  $("pollBtn").addEventListener("click", openPoll);
  $("pollPick").addEventListener("change", drawPoll);
  $("pollClose").addEventListener("click", () => $("overlay").classList.remove("show"));
  $("exportBtn").addEventListener("click", () => {
    const rows = [["utc", "session_met", "event"], ...events.slice().reverse().map((e) => [e.utc, e.met, e.msg])];
    const csv = rows.map((r) => r.map((c) => `"${String(c).replace(/"/g, '""')}"`).join(",")).join("\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
    a.download = `${mission}-event-log.csv`;
    a.click();
  });

  setInterval(() => {
    const now = new Date();
    $("utc").textContent = utcStr(now);
    $("smet").textContent = metStart ? metStr((now - metStart) / 1000) : "T+00:00:00";
    fleet.forEach((sc) => {
      const stale = staleFor(sc);
      if (sc.aos && stale) { sc.aos = false; log(t("losEvt", { s: sc.cs }), "bad"); }
      render(sc);
    });
    if ($("overlay").classList.contains("show")) drawPoll();
  }, 1000);
  setInterval(() => fleet.forEach((sc) => { sc.coIdx++; renderCallout(sc); }), 4000);

  applyLang();
  log(t("loaded", { b: BUILD }), "info");
  connect();
  renderLive();
})();
