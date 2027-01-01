const API = "/api/v1/music";
const $ = (id) => document.getElementById(id);
const title = (s) => (s[0].toUpperCase() + s.slice(1)).replaceAll("_", " ");
const audio = $("audio");

// What each raga's name or use tells you. The symbols are drawn in art.svg.
const ABOUT = {
  mohanam: "Five bright notes. The name means enchanting, so it gets a peacock feather.",
  hamsadhwani: "Five notes, often sung to open a concert. The name means the call of the swan.",
  shankarabharanam: "All seven notes. The name means the ornament of Shiva, who wears the crescent moon.",
  kalyani: "All seven notes, with a raised Ma. The name means auspicious, so it gets a lotus.",
  mayamalavagowla: "Students learn their first lessons in this raga, traditionally at sunrise.",
};
const SEMITONE = { S: 0, R1: 1, R2: 2, R3: 3, G1: 2, G2: 3, G3: 4, M1: 5, M2: 6, P: 7, D1: 8, D2: 9, D3: 10, N1: 9, N2: 10, N3: 11 };

let options, tune, phrases = [], scale = [], shown = null, job = 0;
const chosen = (name) => document.querySelector(`input[name=${name}]:checked`).value;

/* ---------- talking to the server ---------- */

async function request(path, params) {
  let res;
  try { res = await fetch(`${API}${path}?${new URLSearchParams(params)}`); }
  catch { throw new Error("Could not reach the server. Check your connection and try again."); }
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(typeof body.detail === "string" ? body.detail : "The tune could not be made. Try again.");
  }
  return res;
}

function say(text, isError = false) {
  $("status").textContent = text;
  $("status").className = isError ? "error" : "";
}

/* ---------- drawing ---------- */

// A smooth curve through the points (Catmull-Rom).
function curve(points, steps = 16) {
  const at = (i) => points[Math.max(0, Math.min(points.length - 1, i))];
  const out = [];
  for (let i = 0; i < points.length - 1; i++) {
    const [a, b, c, d] = [at(i - 1), at(i), at(i + 1), at(i + 2)];
    for (let k = 0; k < steps; k++) {
      const t = k / steps;
      out.push([0, 1].map((j) => 0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3)));
    }
  }
  return [...out, points.at(-1)];
}

// Hair: the same plait lobe as in the drawing, flipped left and right along the curve.
function braid(points, width) {
  let html = "", gap = 0, turn = 1;
  const line = curve(points, 24);
  for (let i = 1; i < line.length; i++) {
    const [x, y] = line[i], [px, py] = line[i - 1];
    gap += Math.hypot(x - px, y - py);
    if (gap < width * 0.5) continue;
    gap = 0;
    turn = -turn;
    const angle = (Math.atan2(y - py, x - px) * 180) / Math.PI;
    html += `<g transform="translate(${x} ${y}) rotate(${angle}) scale(${width / 24} ${(turn * width) / 24})"><path class="lobe" d="M-15,2 Q-12,-12 3,-15 Q17,-13 15,1 Q8,8 -2,5 Q-9,1 -15,2Z"/><path class="shine" d="M-6,-6 Q1,-11 8,-7"/></g>`;
  }
  // a gold cap with black tassels at the end
  const [x, y] = points.at(-1);
  html += `<g transform="translate(${x} ${y}) scale(${width / 20})">${[-15, -7.5, 0, 7.5, 15].map((dy) => `<circle class="ink" cx="${37 - Math.abs(dy) / 5}" cy="${dy}" r="5"/>`).join("")}<path class="gold line small" d="M-6,-6 h8 q10,-4 14,-12 h10 v36 h-10 q-4,-8 -14,-12 h-8z"/><path class="ink" d="M19,-17 h2 v34 h-2z"/>${[-10, 0, 10].map((dy) => `<circle class="red" cx="12" cy="${dy * 0.7}" r="2"/>`).join("")}</g>`;
  return html;
}

const letter = (swara) => swara[0];
const size = (beats) => 30 + 10 * Math.min(beats, 2); // longer note, bigger flower

// A flower you can press. Its centre is at x, y.
function flower(note, [x, y], px, label, onclick) {
  const button = document.createElement("button");
  button.type = "button";
  button.style.left = x + "px";
  button.style.top = y + "px";
  button.setAttribute("aria-label", `${note.swara.replace("'", " high").replace(",", " low")}, ${label}`);
  button.innerHTML = `<svg class="bloom" width="${px}" height="${px}" viewBox="0 0 64 64"><use href="#flower"/><text x="32" y="42">${letter(note.swara)}</text></svg>`;
  button.onclick = onclick;
  note.flower = button;
  return button;
}

// The raga's scale, as flowers in the braid that grows out of the face in the banner.
function drawBraid() {
  const banner = $("banner").getBoundingClientRect(), face = $("face").getBoundingClientRect();
  const k = face.width / 510; // the face is drawn 510 wide
  const on = (x, y) => [face.left - banner.left + (x - 60) * k, face.top - banner.top + (y - 30) * k];
  const floor = banner.height - 40, phone = banner.width <= 700;
  const from = phone ? 62 : on(590, 0)[0] + 36, to = phone ? banner.width - 78 : Math.min(banner.width - 92, banner.width / 2 + 560);
  const places = scale.map((n, i) => [from + (i / (scale.length - 1)) * (to - from), floor - 6 - (n.semitone / 12) * (phone ? 34 : 58)]);
  const start = phone ? [on(154, 371), on(20, 470), [22, floor - 40], [34, floor - 4]] : [on(154, 371), on(0, 477), on(-50, 602), [on(70, 0)[0], floor], [on(365, 0)[0], floor]];
  $("jada").innerHTML = braid([...start, ...places, [to + 30, floor - 4]], Math.max(16, 42 * k));
  $("flowers").replaceChildren(...scale.map((n, i) => flower(n, places[i], phone ? 36 : 50, "play this note", () => pluck(n, n.flower))));
}

function drawScale() {
  const raga = options.ragas.find((r) => r.key === chosen("raga"));
  const names = raga.arohanam.length > 1 && raga.arohanam.at(-1).startsWith("S") ? raga.arohanam.slice(0, -1) : raga.arohanam;
  scale = [...names, "S'"].map((swara) => ({ swara, semitone: swara === "S'" ? 12 : SEMITONE[swara] }));
  drawBraid();
}

// The phrase being played, as flowers on the strings of the tambura.
function drawStrings(notes) {
  const box = $("tambura").getBoundingClientRect(), neck = document.querySelector(".neck").getBoundingClientRect();
  const first = notes[0].start, length = notes.at(-1).start + notes.at(-1).beats - first;
  const biggest = box.height * 0.3;
  const room = (neck.width - biggest * 0.3) / length; // pixels per beat
  const smallest = box.height * 0.15;
  $("strings").replaceChildren(...notes.map((n) => {
    const px = Math.min(biggest, (size(n.beats) / 50) * biggest, Math.max(smallest, room * n.beats * 1.35));
    const x = neck.left - box.left + 6 + (n.start - first) * room + Math.min(n.beats * room, biggest) / 2;
    const y = box.height / 2 - ((n.semitone - 6) / 11) * box.height * 0.26;
    return flower(n, [x, y], px, "play from here", () => playFrom(n.start));
  }));
}

// One phrase in the whole tune: flowers on a green thread.
function drawPhrase(phrase) {
  const button = phrase.button;
  const w = button.clientWidth, h = button.clientHeight, notes = phrase.notes;
  const length = phrase.end - phrase.start, pad = 34;
  const at = (n) => [pad + ((n.start - phrase.start + Math.min(n.beats, 0.5) / 2) / length) * (w - pad * 1.5), h - 28 - ((n.semitone + 5) / 22) * (h - 56)];
  const d = curve([[6, h - 40], ...notes.map(at), [w - 6, h - 40]]).map((p) => p.map((v) => v.toFixed(1)).join()).join(" ");
  const room = (w - pad * 1.5) / length;
  button.innerHTML = `<svg aria-hidden="true"><path class="thread" d="M${d}"/>${notes.map((n) => {
    const [x, y] = at(n), r = Math.min(size(n.beats), Math.max(23, room * n.beats * 1.3));
    return `<g class="note"><svg class="bloom" x="${x - r / 2}" y="${y - r / 2}" width="${r}" height="${r}" viewBox="0 0 64 64"><use href="#flower"/><text x="32" y="42">${letter(n.swara)}</text></svg></g>`;
  }).join("")}</svg>`;
  const marks = button.querySelectorAll(".note");
  notes.forEach((n, i) => (n.mark = marks[i]));
}

function drawScore() {
  phrases = [];
  $("score").replaceChildren(...tune.sections.flatMap((section) => {
    const heading = document.createElement("h2");
    heading.textContent = section.name;
    const box = document.createElement("div");
    box.className = "phrases" + (tune.style === "alapana" ? " long" : "");
    for (const { notes } of section.phrases) {
      const button = document.createElement("button");
      button.type = "button";
      const phrase = { notes, button, start: notes[0].start, end: notes.at(-1).start + notes.at(-1).beats };
      button.setAttribute("aria-label", `Play from ${notes.map((n) => n.swara).join(" ")}`);
      button.onclick = () => playFrom(phrase.start);
      phrases.push(phrase);
      box.append(button);
    }
    return [heading, box];
  }));
  phrases.forEach(drawPhrase);
}

/* ---------- sound ---------- */

let speaker;
function pluck(note, button) { // a soft string sound, for trying the notes of a raga
  speaker ??= new AudioContext();
  speaker.resume();
  const t = speaker.currentTime, volume = speaker.createGain();
  volume.gain.setValueAtTime(0.0001, t);
  volume.gain.exponentialRampToValueAtTime(0.35, t + 0.01);
  volume.gain.exponentialRampToValueAtTime(0.0001, t + 1.3);
  volume.connect(speaker.destination);
  const tone = speaker.createOscillator();
  tone.type = "triangle";
  tone.frequency.value = 261.63 * 2 ** (note.semitone / 12); // Sa is middle C, like the tunes
  tone.connect(volume);
  tone.start(t);
  tone.stop(t + 1.4);
  button.classList.add("now");
  setTimeout(() => button.classList.remove("now"), 450);
}

const seconds = (beat) => (beat * 60) / tune.suggested_bpm;
function playFrom(beat) {
  audio.currentTime = seconds(beat) + 0.01;
  audio.play().catch(() => {});
  show();
}
const clock = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

// Light up the flower being played, and bring its phrase onto the braid.
function show() {
  if (!tune) return;
  const beat = (audio.currentTime * tune.suggested_bpm) / 60;
  const started = audio.currentTime > 0 && !audio.ended;
  const phrase = phrases.find((p) => beat < p.end) ?? phrases.at(-1);
  if (phrase.notes !== shown) { shown = phrase.notes; drawStrings(shown); }
  const sung = started && phrase.notes.find((n) => beat >= n.start && beat < n.start + n.beats);
  for (const s of scale) s.flower.classList.toggle("now", !!sung && (s.semitone === 12 ? sung.semitone >= 12 && sung.semitone % 12 === 0 : sung.semitone !== 12 && (sung.semitone + 12) % 12 === s.semitone));
  for (const p of phrases) {
    p.button.classList.toggle("on", started && p === phrase);
    for (const n of p.notes) {
      const now = started && beat >= n.start && beat < n.start + n.beats;
      n.mark.classList.toggle("now", now);
      if (p === phrase) n.flower.classList.toggle("now", now);
    }
  }
  const total = audio.duration || 0;
  $("seek").max = total || 1;
  $("seek").value = audio.currentTime;
  $("time").textContent = `${clock(audio.currentTime)} / ${clock(total)}`;
}

function follow() {
  show();
  if (!audio.paused) requestAnimationFrame(follow);
}

function buttonState() {
  document.body.classList.toggle("playing", !audio.paused);
  $("play").setAttribute("aria-label", audio.paused ? "Play" : "Pause");
  $("playicon").setAttribute("d", audio.paused ? "M6 3l15 9-15 9z" : "M5 3h5v18H5zM14 3h5v18h-5z");
}

/* ---------- making a tune ---------- */

async function compose(isNew) {
  const mine = ++job; // ignore an older request that finishes late
  audio.pause();
  $("go").disabled = true;
  say(isNew ? "Composing…" : "Changing the instrument…");
  const slow = setTimeout(() => say("Still working. This free server is slow, so it can take up to a minute."), 5000);
  try {
    const choice = isNew
      ? { raga: chosen("raga"), style: chosen("style"), cycles: 6 }
      : { raga: tune.key, style: tune.style, cycles: tune.cycles, seed: tune.seed };
    const next = isNew ? { ...(await (await request("/tune", choice)).json()), key: choice.raga } : tune;
    const sound = { ...choice, seed: next.seed, instrument: chosen("instrument") };
    // wav is much quicker to make than mp3, so mp3 is only made for a download
    const blob = await (await request("/audio", { ...sound, format: "wav" })).blob();
    if (mine !== job) return;
    tune = next;
    if (audio.src) URL.revokeObjectURL(audio.src);
    audio.src = URL.createObjectURL(blob);
    $("download").href = `${API}/audio?${new URLSearchParams({ ...sound, format: "mp3" })}`;
    $("download").download = `svara-${tune.key}-${tune.style}-${tune.seed}.mp3`;
    $("name").textContent = `${tune.raga}, ${title(tune.style)}`;
    $("result").hidden = false;
    shown = null;
    drawScore();
    show();
    const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (isNew) $("tambura").scrollIntoView({ block: innerWidth <= 700 ? "start" : "center", behavior: calm ? "auto" : "smooth" });
    $("go").textContent = "Compose another";
    say("Change the instrument to hear the same tune played differently.");
    audio.play().catch(() => {}); // some browsers want a tap on play
  } catch (error) {
    if (mine === job) say(error.message, true);
  } finally {
    clearTimeout(slow);
    if (mine === job) $("go").disabled = false;
  }
}

function pickRaga() {
  const key = chosen("raga");
  document.body.dataset.raga = key;
  $("emblem").setAttribute("href", "#" + key);
  $("emblem").setAttribute("class", "for-" + key);
  const raga = options.ragas.find((r) => r.key === key);
  $("about").textContent = ABOUT[key] ?? `${raga.name} goes up ${raga.arohanam.join(" ")} and comes down ${raga.avarohanam.join(" ")}.`;
  if (tune) { // a new raga puts the old tune away
    job++;
    audio.pause();
    tune = null;
    $("result").hidden = true;
    $("go").disabled = false;
    $("go").textContent = "Compose a tune";
  }
  say("");
  drawScale();
}

/* ---------- start ---------- */

$("form").addEventListener("submit", (e) => { e.preventDefault(); compose(true); });
$("play").addEventListener("click", () => (audio.paused ? audio.play().catch(() => {}) : audio.pause()));
$("seek").addEventListener("input", (e) => { audio.currentTime = e.target.value; show(); });
for (const event of ["play", "pause", "ended"]) audio.addEventListener(event, buttonState);
for (const event of ["play", "seeked", "ended", "loadedmetadata"]) audio.addEventListener(event, follow);

/* ---------- the instrument list ---------- */

function showInstrument() {
  const key = chosen("instrument");
  $("pickname").textContent = title(key);
  $("pickpic").setAttribute("href", "#i-" + key);
}

let heldInstrument; // what was chosen when the list opened
function openMenu() {
  heldInstrument = chosen("instrument");
  const menu = $("menu"), button = $("pick").getBoundingClientRect();
  menu.hidden = false;
  const below = innerHeight - button.bottom;
  menu.classList.toggle("up", below < menu.offsetHeight + 12 && button.top > below);
  $("pick").setAttribute("aria-expanded", "true");
  menu.querySelector(":checked").focus({ preventScroll: true });
  menu.scrollIntoView({ block: "nearest" }); // on a very small phone the list can start below the screen
}
function closeMenu(backToButton) {
  if ($("menu").hidden) return;
  $("menu").hidden = true;
  $("pick").setAttribute("aria-expanded", "false");
  if (backToButton) $("pick").focus();
  if (tune && chosen("instrument") !== heldInstrument) compose(false); // same tune, new sound
}
$("pick").addEventListener("click", () => ($("menu").hidden ? openMenu() : closeMenu(true)));
// arrow keys also send a click, but with detail 0, so they move along the list without closing it
$("menu").addEventListener("click", (e) => { if (e.detail > 0 && e.target.matches("input")) closeMenu(true); });
$("picker").addEventListener("keydown", (e) => {
  if ($("menu").hidden || !["Escape", "Enter", " "].includes(e.key)) return;
  e.preventDefault();
  closeMenu(true);
});
document.addEventListener("pointerdown", (e) => { if (!$("picker").contains(e.target)) closeMenu(false); });
$("picker").addEventListener("focusout", (e) => { if (e.relatedTarget && !$("picker").contains(e.relatedTarget)) closeMenu(false); });

function redraw() {
  if (scale.length) drawBraid();
  if (tune) { drawStrings(shown); phrases.forEach(drawPhrase); show(); }
}
let resizing;
addEventListener("resize", () => { clearTimeout(resizing); resizing = setTimeout(redraw, 120); });
document.fonts.ready.then(redraw);

const radio = (name, key, inside, checked) => `<label><input type="radio" name="${name}" value="${key}"${checked ? " checked" : ""}>${inside}</label>`;

(async () => {
  const slow = setTimeout(() => say("The server is waking up. This can take a minute."), 4000);
  try {
    $("art").innerHTML = await (await fetch("/static/art.svg")).text();
    options = await (await request("/options", {})).json();
    const order = Object.keys(ABOUT).reverse();
    options.ragas.sort((a, b) => order.indexOf(a.key) - order.indexOf(b.key));
    $("ragas").innerHTML = options.ragas.map((r, i) => radio("raga", r.key, `<svg aria-hidden="true"><use class="for-${r.key}" href="#${r.key}"/></svg>${r.name}`, i === 0)).join("");
    $("styles").innerHTML = options.styles.map((s, i) => radio("style", s.key, title(s.key), i === 0)).join("");
    // "guitar" is the same sound as one of the two named guitars, so it is left out
    $("menu").innerHTML = options.instruments.filter((i) => i !== "guitar").map((i, n) => radio("instrument", i, `<svg aria-hidden="true"><use href="#i-${i}"/></svg>${title(i)}`, n === 0)).join("");
    const mood = () => { $("mood").textContent = options.styles.find((s) => s.key === chosen("style")).description; };
    $("styles").addEventListener("change", mood);
    mood();
    $("menu").addEventListener("change", showInstrument);
    showInstrument();
    $("ragas").addEventListener("change", pickRaga);
    pickRaga();
    $("go").disabled = false;
  } catch (error) { say(error.message, true); }
  finally { clearTimeout(slow); }
})();
