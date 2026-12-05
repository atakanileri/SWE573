// The page is plain HTML. Every list, save and login goes to the FastAPI app
// on this same origin (see /docs). The login token is kept in localStorage
// and sent as "Authorization: Bearer ...".

const TOKEN_KEY = "ica_token";

let token = localStorage.getItem(TOKEN_KEY);
let me = null;
let crafts = [];
let categories = [];
let tags = [];
let chip = "All";
let view = "home";
let editingId = null;
let selectedCategory = "";
let selectedTags = [];
let current = null;
let searchTimer = null;
// One map on the form, one on the open post. Leaflet keeps state on the object.
let formMap = null;
let formMarker = null;
let formCircle = null;
let detailMap = null;
// Photos the form is holding. id is set once the file is in the database.
// file is set for a photo that is still only in the browser. src is a blob
// URL (or empty if a saved photo could not be fetched). The first item is
// the cover. Removed saved ids wait here until the next save.
let formPhotos = [];
let removedPhotoIds = [];
let photoKey = 1;
let editingStatus = null;
const MAX_PHOTOS = 7;
const MAX_PHOTO_BYTES = 2 * 1024 * 1024;

function $(id) {
  return document.getElementById(id);
}

function esc(value) {
  return String(value == null ? "" : value).replace(/[&<>"']/g, function (ch) {
    return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch];
  });
}

function errorText(data) {
  if (!data || data.detail == null) return "Something went wrong.";
  const detail = data.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map(function (item) {
        if (typeof item === "string") return item;
        if (item && item.msg) return item.msg;
        return "";
      })
      .filter(Boolean)
      .join(" ");
  }
  return "Something went wrong.";
}

function toast(message) {
  const el = $("toast");
  el.textContent = message;
  el.className = "toast show";
  clearTimeout(el._t);
  el._t = setTimeout(function () {
    el.className = "toast";
  }, 2600);
}

async function api(method, path, body) {
  const opts = { method: method, headers: {} };
  if (token) opts.headers.Authorization = "Bearer " + token;
  if (body !== undefined) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch(path, opts);
  } catch (err) {
    return { ok: false, status: 0, data: { detail: "Could not reach the API." } };
  }
  let data = null;
  const text = await response.text();
  if (text) {
    try {
      data = JSON.parse(text);
    } catch (err) {
      data = { detail: text };
    }
  }
  const result = { ok: response.ok, status: response.status, data: data };
  const isAuthAttempt = path === "/api/auth/login" || path === "/api/auth/register";
  if (response.status === 401 && token && !isAuthAttempt) {
    clearSession();
    showLanding("Your session ended. Please log in again.");
    result.loggedOut = true;
  }
  return result;
}

// api() always sends JSON. A file needs multipart, and setting Content-Type
// ourselves would drop the boundary the browser has to add.
async function apiUpload(path, formData) {
  const opts = { method: "POST", headers: {}, body: formData };
  if (token) opts.headers.Authorization = "Bearer " + token;
  let response;
  try {
    response = await fetch(path, opts);
  } catch (err) {
    return { ok: false, status: 0, data: { detail: "Could not reach the API." } };
  }
  let data = null;
  const text = await response.text();
  if (text) {
    try {
      data = JSON.parse(text);
    } catch (err) {
      data = { detail: text };
    }
  }
  const result = { ok: response.ok, status: response.status, data: data };
  if (response.status === 401 && token) {
    clearSession();
    showLanding("Your session ended. Please log in again.");
    result.loggedOut = true;
  }
  return result;
}

function httpImage(url) {
  if (url && /^https?:\/\//i.test(url)) return url;
  return "";
}

async function fetchBlobUrl(path) {
  // An img tag cannot send the bearer token, so the page fetches the bytes
  // and shows a blob URL. The image route still requires a login.
  try {
    const response = await fetch(path, {
      headers: token ? { Authorization: "Bearer " + token } : {},
    });
    if (!response.ok) return "";
    return URL.createObjectURL(await response.blob());
  } catch (err) {
    return "";
  }
}

function clearSession() {
  token = null;
  me = null;
  localStorage.removeItem(TOKEN_KEY);
}

function saveSession(data) {
  token = data.token;
  me = data.user;
  localStorage.setItem(TOKEN_KEY, token);
}

function show(which) {
  $("vHome").className = which === "home" ? "" : "hide";
  $("vForm").className = which === "form" ? "" : "hide";
  $("vProposals").className = which === "proposals" ? "" : "hide";
  $("vReports").className = which === "reports" ? "" : "hide";
  $("vAnalytics").className = which === "analytics" ? "" : "hide";
  $("vLanding").className = which === "landing" ? "" : "hide";
  $("hdr").className = which === "landing" ? "hide" : "";
  window.scrollTo(0, 0);
}

function recordVisit(path) {
  // One row per view. The server stores the page name and the time.
  // It does not store an IP address. A failure must not block the page,
  // and this does not go through api(), so a failed write cannot log us out.
  return fetch("/api/visits", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ path: path }),
  }).catch(function () {});
}

function showLanding(message) {
  show("landing");
  const err = $("landingError");
  const note = $("landingNote");
  if (note) {
    note.textContent = "";
    note.classList.add("hide");
  }
  if (message) {
    err.textContent = message;
    err.classList.remove("hide");
  } else {
    err.textContent = "";
    err.classList.add("hide");
  }
}

function showLandingNote(message) {
  show("landing");
  $("landingError").classList.add("hide");
  const note = $("landingNote");
  note.textContent = message;
  note.classList.remove("hide");
}

function setAuthMode(registering) {
  $("loginForm").className = registering ? "hide" : "";
  $("registerForm").className = registering ? "" : "hide";
  $("showRegister").textContent = registering ? "Back to log in" : "Create an account";
  $("resendVerify").classList.toggle("hide", registering);
  $("landingError").classList.add("hide");
  $("landingNote").classList.add("hide");
}

async function enterApp() {
  $("userBtn").textContent = me.display_name + " ▾";
  $("mReports").className = me && me.is_admin ? "" : "hide";
  $("mAnalytics").className = me && me.is_admin ? "" : "hide";
  recordVisit("browse");
  show("home");
  view = "home";
  chip = "All";
  $("q").value = "";
  await loadMeta();
  renderChips();
  await loadCrafts();
  refreshDraftCount();
}

async function loadMeta() {
  const cats = await api("GET", "/api/categories");
  const tagRes = await api("GET", "/api/tags");
  if (cats.ok) categories = cats.data;
  if (tagRes.ok) tags = tagRes.data;
}

function renderChips() {
  const names = ["All"].concat(categories).concat(tags.map(function (t) { return "#" + t; }));
  $("chips").innerHTML = names
    .map(function (name) {
      const on = name === chip ? " on" : "";
      return '<button type="button" class="chip' + on + '" data-chip="' + esc(name) + '">' + esc(name) + "</button>";
    })
    .join("");
}

function craftsUrl() {
  const params = new URLSearchParams();
  // My posts and My drafts are separate lists. The feed and the search box
  // never ask for drafts. Search on the server skips drafts too, unless the
  // request is this drafts list.
  if (view === "mine") {
    params.set("mine", "true");
    params.set("status", "published");
  } else if (view === "drafts") {
    params.set("mine", "true");
    params.set("status", "draft");
  } else if (view === "favs") params.set("favorites", "true");
  else {
    const q = $("q").value.trim();
    if (q) params.set("q", q);
    if (chip !== "All") {
      if (chip.charAt(0) === "#") params.set("tag", chip.slice(1));
      else params.set("category", chip);
    }
  }
  const query = params.toString();
  return "/api/crafts" + (query ? "?" + query : "");
}

function sectionTitle() {
  if (view === "mine") return "My posts";
  if (view === "drafts") return "My drafts";
  if (view === "favs") return "Favorites";
  return "";
}

function setNav(browsing) {
  $("nBrowse").className = "navlink" + (browsing && view === "home" ? " cur" : "");
  $("nMine").className = "navlink" + (browsing && view === "mine" ? " cur" : "");
  $("nDrafts").className = "navlink" + (browsing && view === "drafts" ? " cur" : "");
}

function emptyMessage() {
  if (view === "drafts") {
    return "No drafts yet. On the new craft form, Save as Draft keeps an unfinished post private.";
  }
  if (view === "mine") return "You have not published a craft yet.";
  if (view === "favs") return "No favorites yet.";
  // Home search and the chips only list published posts, so say so.
  if (view === "home" && ($("q").value.trim() || chip !== "All")) {
    return "No published crafts match.";
  }
  return "Nothing here yet.";
}

async function loadCrafts() {
  $("filters").className = "top" + (view === "home" ? "" : " hide");
  const title = sectionTitle();
  $("secTitle").textContent = title;
  $("secTitle").className = "sec" + (title ? "" : " hide");
  setNav(true);
  $("grid").innerHTML = '<div class="empty">Loading…</div>';
  const res = await api("GET", craftsUrl());
  if (!res.ok) {
    if (!res.loggedOut) $("grid").innerHTML = '<div class="empty">' + esc(errorText(res.data)) + "</div>";
    return;
  }
  crafts = res.data;
  await renderGrid();
}

async function ensureCover(craft) {
  if (craft.coverReady) return;
  const images = (craft.images || []).slice().sort(function (a, b) {
    return a.position - b.position;
  });
  if (images.length) craft.coverSrc = await fetchBlobUrl(images[0].url);
  else craft.coverSrc = httpImage(craft.image_url);
  craft.coverReady = true;
}

async function ensureGallery(craft) {
  if (craft._srcs) return;
  const images = (craft.images || []).slice().sort(function (a, b) {
    return a.position - b.position;
  });
  if (!images.length) {
    const link = httpImage(craft.image_url);
    craft._srcs = link ? [link] : [];
    craft.coverSrc = link;
    craft.coverReady = true;
    return;
  }
  const srcs = [];
  for (let i = 0; i < images.length; i++) {
    const src = await fetchBlobUrl(images[i].url);
    if (src) srcs.push(src);
  }
  craft._srcs = srcs;
  craft.coverSrc = srcs[0] || "";
  craft.coverReady = true;
}

// One letter per craft family. styles.css paints .swatch.t, .ph-t, and the rest.
function swatchKey(category) {
  const known = {
    textiles: "t",
    pottery: "p",
    carving: "c",
    jewelry: "j",
    painting: "n",
    embroidery: "e",
    metalwork: "m",
  };
  const name = String(category || "").trim().toLowerCase();
  return known[name] || "other";
}

function photoHtml(craft, tall) {
  const height = tall ? Math.max((craft.card_height || 240) + 80, 360) : craft.card_height || 220;
  const alt = esc(craft.title) + (tall ? " — photo" : "");
  const src = craft.coverSrc || httpImage(craft.image_url);
  let img = "";
  if (src) img = '<img alt="' + alt + '" src="' + esc(src) + '">';
  return (
    '<div class="ph ph-' + swatchKey(craft.category) + '" style="height:' + height + 'px">' +
    img +
    '<div class="ic">▧</div><div class="pn">' + esc(craft.title) + (tall ? " — photo" : "") + "</div></div>"
  );
}

function detailPhotos(craft) {
  const srcs = craft._srcs || [];
  if (!srcs.length) return photoHtml(craft, true);
  const height = Math.max((craft.card_height || 240) + 80, 280);
  return (
    '<div class="gallery">' +
    srcs
      .map(function (src, index) {
        const alt = esc(craft.title || "Craft") + " — photo " + (index + 1);
        const boxHeight = index === 0 ? height : 200;
        return (
          '<div class="zoombox" style="height:' + boxHeight + 'px">' +
          '<img alt="' + alt + '" src="' + esc(src) + '"></div>'
        );
      })
      .join("") +
    "</div>"
  );
}

// The round lens follows the cursor and shows that spot at 2.5x.
// The photo is object-fit: cover, so the zoom uses the same crop.
function bindMagnifier(box) {
  const img = box.querySelector("img");
  if (!img || box.querySelector(".lens")) return;
  const lens = document.createElement("div");
  lens.className = "lens";
  box.appendChild(lens);
  const zoom = 2.5;

  function hide() {
    lens.style.display = "none";
  }

  box.addEventListener("mousemove", function (event) {
    const rect = box.getBoundingClientRect();
    const x = event.clientX - rect.left;
    const y = event.clientY - rect.top;
    if (x < 0 || y < 0 || x > rect.width || y > rect.height || !img.naturalWidth) {
      hide();
      return;
    }
    const scale = Math.max(rect.width / img.naturalWidth, rect.height / img.naturalHeight);
    const dispW = img.naturalWidth * scale;
    const dispH = img.naturalHeight * scale;
    const px = x + (dispW - rect.width) / 2;
    const py = y + (dispH - rect.height) / 2;
    const size = Math.max(72, Math.min(140, Math.round(Math.min(rect.width, rect.height) * 0.55)));
    lens.style.display = "block";
    lens.style.width = size + "px";
    lens.style.height = size + "px";
    lens.style.left = x - size / 2 + "px";
    lens.style.top = y - size / 2 + "px";
    lens.style.backgroundImage = "url(" + JSON.stringify(img.src) + ")";
    lens.style.backgroundSize = dispW * zoom + "px " + dispH * zoom + "px";
    lens.style.backgroundPosition = -(px * zoom - size / 2) + "px " + -(py * zoom - size / 2) + "px";
  });
  box.addEventListener("mouseleave", hide);
}

function bindMagnifiers(root) {
  root.querySelectorAll(".zoombox").forEach(bindMagnifier);
}

async function renderGrid() {
  if (!crafts.length) {
    $("grid").innerHTML = '<div class="empty">' + esc(emptyMessage()) + "</div>";
    return;
  }
  await Promise.all(crafts.map(ensureCover));
  $("grid").innerHTML = crafts
    .map(function (craft) {
      const heart = craft.status === "draft"
        ? ""
        : '<button type="button" class="heart' + (craft.favorited ? " on" : "") + '" data-fav="' + craft.id + '" aria-label="Favorite">' +
          (craft.favorited ? "♥" : "♡") + "</button>";
      const badge = craft.status === "draft" ? '<span class="badge">Draft · only you can see this</span>' : "";
      const category = craft.category ? '<div class="cat">' + esc(craft.category) + "</div>" : "";
      const maker = craft.author_name ? esc(craft.author_name) + " · " : "";
      return (
        '<div class="card" tabindex="0" role="link" data-id="' + craft.id + '">' +
        '<div class="swatch ' + swatchKey(craft.category) + '"></div>' +
        photoHtml(craft, false) +
        '<div class="cb">' + category +
        '<div class="ct">' + esc(craft.title) + "</div>" +
        '<div class="loc">' + maker + '<i class="pin"></i>' + esc(craft.location_text || "Location not set") + "</div>" +
        badge + heart + "</div></div>"
      );
    })
    .join("");
}

// OpenStreetMap tiles. No API key. The attribution is required by their policy.
const TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const TILE_ATTR = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>';
const MAP_START = [20, 0];
const MAP_START_ZOOM = 2;

function weftColor(name, fallback) {
  // Leaflet wants a colour string. The page stores those on :root.
  const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  return value || fallback;
}

function pinIcon() {
  // A clay pin with a walnut edge, not Leaflet's blue image.
  return L.divIcon({
    className: "map-pin-wrap",
    html: '<span class="map-pin"></span>',
    iconSize: [22, 22],
    iconAnchor: [11, 20],
  });
}

function areaStyle(meters) {
  const clay = weftColor("--clay", "#c2755a");
  const walnut = weftColor("--walnut", "#6b4a32");
  return {
    radius: meters,
    color: walnut,
    weight: 2,
    fillColor: clay,
    fillOpacity: 0.22,
  };
}

function locationMode() {
  const picked = document.querySelector("#locMode input:checked");
  if (picked && picked.value === "area") return "area";
  return "pin";
}

function chooseLocationMode(mode) {
  const value = mode === "area" ? "area" : "pin";
  document.querySelectorAll("#locMode input").forEach(function (input) {
    input.checked = input.value === value;
  });
}

function radiusKm() {
  // The slider only goes from 1 to 50. The number box is clamped to the same range.
  let n = Math.round(Number($("iRadiusNum").value));
  if (!Number.isFinite(n)) n = 10;
  if (n < 1) n = 1;
  if (n > 50) n = 50;
  return n;
}

function setRadius(n) {
  let value = Math.round(Number(n));
  if (!Number.isFinite(value)) value = 10;
  if (value < 1) value = 1;
  if (value > 50) value = 50;
  $("iRadius").value = String(value);
  $("iRadiusNum").value = String(value);
  $("radiusReadout").textContent = value + " km";
}

function currentPoint() {
  const lat = numOrNull($("iLat").value);
  const lng = numOrNull($("iLng").value);
  if (lat == null || lng == null || Number.isNaN(lat) || Number.isNaN(lng)) return null;
  return [lat, lng];
}

function dropFormLayers() {
  if (!formMap) return;
  if (formMarker) {
    formMap.removeLayer(formMarker);
    formMarker = null;
  }
  if (formCircle) {
    formMap.removeLayer(formCircle);
    formCircle = null;
  }
}

function onFormMarkerDrag() {
  const point = formMarker.getLatLng();
  $("iLat").value = point.lat.toFixed(5);
  $("iLng").value = point.lng.toFixed(5);
  syncFormMap(false);
}

function syncFormMap(refit) {
  if (!formMap) return;
  const area = locationMode() === "area";
  $("radiusRow").classList.toggle("hide", !area);
  const point = currentPoint();
  if (!point) {
    dropFormLayers();
    $("fLocLbl").textContent = area
      ? "Click the map to set the center of the area. Publishing still needs the place name."
      : "Click the map to drop a pin, or type a latitude and longitude. Publishing still needs the place name.";
    return;
  }
  if (!formMarker) {
    formMarker = L.marker(point, { draggable: true, icon: pinIcon() }).addTo(formMap);
    formMarker.on("dragend", onFormMarkerDrag);
  } else {
    formMarker.setLatLng(point);
  }
  if (area) {
    const meters = radiusKm() * 1000;
    if (!formCircle) {
      formCircle = L.circle(point, areaStyle(meters)).addTo(formMap);
    } else {
      formCircle.setLatLng(point);
      formCircle.setRadius(meters);
    }
    $("fLocLbl").textContent = "Area of about " + radiusKm() + " km. Other people will see the circle, not this pin.";
    if (refit) formMap.fitBounds(formCircle.getBounds(), { padding: [16, 16], maxZoom: 13 });
  } else {
    if (formCircle) {
      formMap.removeLayer(formCircle);
      formCircle = null;
    }
    $("fLocLbl").textContent = "Exact pin. Other people will see this point.";
    if (refit) formMap.setView(point, formMap.getZoom() < 5 ? 8 : formMap.getZoom());
  }
}

function ensureFormMap() {
  if (typeof L === "undefined") {
    $("fLocLbl").textContent = "The map did not load. You can still type a place name, and a latitude and longitude.";
    return;
  }
  if (!formMap) {
    // scrollWheelZoom is off so the long form can still scroll.
    formMap = L.map("fMap", { scrollWheelZoom: false }).setView(MAP_START, MAP_START_ZOOM);
    L.tileLayer(TILES, { maxZoom: 19, attribution: TILE_ATTR }).addTo(formMap);
    formMap.on("click", function (event) {
      $("iLat").value = event.latlng.lat.toFixed(5);
      $("iLng").value = event.latlng.lng.toFixed(5);
      $("fLoc").classList.remove("err");
      syncFormMap(true);
    });
  }
  syncFormMap(true);
  // The form was hidden until now, so Leaflet measured a zero-height box.
  setTimeout(function () { if (formMap) formMap.invalidateSize(); }, 0);
}

function clearDetailMap() {
  if (!detailMap) return;
  detailMap.remove();
  detailMap = null;
}

function mapCaption(craft) {
  const place = craft.location_text || "Location not set";
  if (craft.location_mode === "area" && craft.radius_km != null) {
    return place + " · about " + craft.radius_km + " km";
  }
  return place;
}

function craftHasMap(craft) {
  if (craft.location_mode === "area" && craft.circle_latitude != null && craft.circle_longitude != null) {
    return true;
  }
  return craft.latitude != null && craft.longitude != null;
}

function mountDetailMap(craft) {
  const el = $("detMap");
  if (!el) return;
  if (typeof L === "undefined") {
    el.textContent = "The map did not load.";
    return;
  }
  const pin = craft.latitude != null && craft.longitude != null
    ? [Number(craft.latitude), Number(craft.longitude)]
    : null;
  const circlePoint = craft.circle_latitude != null && craft.circle_longitude != null
    ? [Number(craft.circle_latitude), Number(craft.circle_longitude)]
    : null;
  detailMap = L.map(el, { scrollWheelZoom: false });
  L.tileLayer(TILES, { maxZoom: 19, attribution: TILE_ATTR }).addTo(detailMap);
  if (craft.location_mode === "area" && circlePoint && craft.radius_km) {
    // A circle cannot report its bounds until the map has a center.
    // Without this, getBounds throws and the popup never gets a close button.
    detailMap.setView(circlePoint, 8);
    const circle = L.circle(circlePoint, areaStyle(Number(craft.radius_km) * 1000)).addTo(detailMap);
    // latitude is only present for the author. Other people get the circle alone.
    if (pin) L.marker(pin, { icon: pinIcon() }).addTo(detailMap);
    detailMap.fitBounds(circle.getBounds(), { padding: [16, 16], maxZoom: 13 });
  } else if (pin) {
    L.marker(pin, { icon: pinIcon() }).addTo(detailMap);
    detailMap.setView(pin, 11);
  } else {
    detailMap.setView(MAP_START, MAP_START_ZOOM);
  }
  setTimeout(function () { if (detailMap) detailMap.invalidateSize(); }, 50);
}

function formatMeasure(value) {
  if (value == null || value === "") return "";
  const n = Number(value);
  if (!Number.isFinite(n)) return String(value);
  return String(n);
}

function hasStructuredSize(craft) {
  return craft.height != null || craft.width != null || craft.depth != null
    || craft.diameter != null || !!craft.unit;
}

function sizeHtml(craft) {
  if (!hasStructuredSize(craft)) {
    return '<div class="kv"><b>Dimensions</b>' + esc(craft.dimensions || "—") + "</div>";
  }
  const unit = craft.unit ? " " + esc(craft.unit) : "";
  function line(label, value) {
    const shown = value == null || value === "" ? "—" : esc(formatMeasure(value)) + unit;
    return '<div class="kv"><b>' + label + "</b>" + shown + "</div>";
  }
  return line("Height", craft.height) +
    line("Width", craft.width) +
    line("Depth", craft.depth) +
    line("Diameter", craft.diameter) +
    '<div class="kv"><b>Unit</b>' + esc(craft.unit || "—") + "</div>";
}

function patternHtml(craft) {
  if (!craft.pattern) return "";
  return '<div class="para"><b>Pattern</b>' + esc(craft.pattern) + "</div>";
}

function youtubeIdFromUrl(url) {
  let parsed;
  try {
    parsed = new URL(String(url || "").trim());
  } catch (e) {
    return "";
  }
  if (parsed.protocol !== "http:" && parsed.protocol !== "https:") return "";
  const host = parsed.hostname.toLowerCase().replace(/^www\./, "");
  const parts = parsed.pathname.split("/").filter(Boolean);
  let id = "";
  if (host === "youtu.be") {
    id = parts[0] || "";
  } else if (host === "youtube.com" || host === "m.youtube.com") {
    if (parts.length === 0 || parts[0] === "watch") {
      id = parsed.searchParams.get("v") || "";
    } else if ((parts[0] === "embed" || parts[0] === "shorts" || parts[0] === "v" || parts[0] === "live") && parts[1]) {
      id = parts[1];
    }
  }
  return /^[A-Za-z0-9_-]{11}$/.test(id) ? id : "";
}

function videoHtml(craft) {
  const id = craft.youtube_id || youtubeIdFromUrl(craft.youtube_url || "");
  if (!id) return "";
  let link = "";
  const page = craft.youtube_url || "";
  if (/^https?:\/\//i.test(page)) {
    link = '<div class="hint"><a href="' + esc(page) + '" target="_blank" rel="noopener noreferrer">Open on YouTube</a></div>';
  }
  return '<div class="video"><iframe src="https://www.youtube.com/embed/' + encodeURIComponent(id) +
    '" title="Video about this craft" allowfullscreen></iframe>' + link + "</div>";
}

function readMeasure(id) {
  const raw = $(id).value.trim();
  if (raw === "") return null;
  const n = Number(raw);
  if (!Number.isFinite(n) || n <= 0 || n > 1000000) return NaN;
  return n;
}

function sizeIsOk(body, publish) {
  const nums = [body.height, body.width, body.depth, body.diameter];
  if (nums.some(function (n) { return Number.isNaN(n); })) return false;
  if (!publish) return true;
  const flat = body.height != null && body.width != null;
  const round = body.diameter != null;
  return (flat || round) && !!body.unit;
}

function pinStyle(lat, lng) {
  if (lat == null || lng == null || lat === "" || lng === "") return "left:50%;top:42%";
  const left = 18 + ((Number(lng) + 180) / 360) * 64;
  const top = 18 + ((70 - Number(lat)) / 130) * 64;
  return "left:" + left.toFixed(1) + "%;top:" + top.toFixed(1) + "%";
}

function fillDetail(craft, preview) {
  clearDetailMap();
  current = craft;
  const tags = (craft.tags || [])
    .map(function (tag) { return '<span class="tag">#' + esc(tag) + "</span>"; })
    .join("");
  let actions = "";
  if (preview) {
    actions = '<span class="hint">Preview — this is how it will look. It is not published yet.</span>';
  } else if (craft.status === "published") {
    actions =
      '<button type="button" class="b' + (craft.favorited ? " on" : "") + '" id="detFav">' +
      (craft.favorited ? "♥ Favorited" : "♡ Favorite") + "</button>" +
      '<button type="button" class="b" id="detRep">⚑ Report</button>';
  }
  if (!preview && craft.owner) {
    actions += '<button type="button" class="b" id="detEdit">Edit</button>' +
      '<button type="button" class="b" id="detDelete">Delete</button>';
  }
  const draftHint = !preview && craft.status === "draft"
    ? '<p class="hint">Draft. Only you can see this, and it is not in the feed or in search. Edit it, then publish when the required fields are filled in.</p>'
    : "";
  const description = craft.description
    ? '<div class="para"><b>Description</b>' + esc(craft.description) + "</div>"
    : "";
  const note = craft.note
    ? '<div class="para"><b>Note from the poster</b>' + esc(craft.note) + "</div>"
    : "";
  // A post with only a place name has nothing to draw. An empty world map
  // would look like a location the author did not choose.
  const mapBox = craftHasMap(craft) ? '<div class="real-map" id="detMap"></div>' : "";
  const ownArea = !preview && craft.location_mode === "area" && craft.latitude != null;
  const mapNote = ownArea
    ? '<p class="hint">You see the center pin because this is your post. Other people see only the circle.</p>'
    : "";
  const categoryLine = craft.category ? '<div class="cat">' + esc(craft.category) + "</div>" : "";
  $("det").innerHTML =
    '<button type="button" class="x" id="closeDet" aria-label="Close">×</button>' +
    '<div class="swatch ' + swatchKey(craft.category) + '"></div>' +
    '<div class="det">' + detailPhotos(craft) +
    '<div class="info">' + categoryLine + '<h1>' + esc(craft.title) + "</h1>" +
    '<div class="by">Posted by ' + esc(craft.author_name || (me && me.display_name) || "") + "</div>" +
    draftHint +
    '<div class="kv"><b>Category</b>' + esc(craft.category || "—") + "</div>" +
    categoryFieldLines(craft) +
    '<div class="kv"><b>Tags</b>' + (tags || "—") + "</div>" +
    description +
    sizeHtml(craft) +
    patternHtml(craft) +
    videoHtml(craft) +
    '<div class="kv"><b>Colors</b><span class="color-line">' + Colors.html(craft.colors) + "</span></div>" +
    '<div class="kv"><b>Tools</b>' + esc(craft.tools || "—") + "</div>" +
    Parts.html(craft) +
    '<div class="para"><b>Backstory</b>' + esc(craft.backstory || "—") + "</div>" +
    note +
    mapBox +
    '<div class="map-caption">' + esc(mapCaption(craft)) + "</div>" +
    mapNote +
    '<div style="margin-top:16px">' + actions + "</div></div></div>" +
    talkSection(preview, craft);
  $("ovDet").classList.add("open");
  mountDetailMap(craft);
  const close = $("closeDet");
  if (close) close.addEventListener("click", function () { closeOv("ovDet"); });
  const fav = $("detFav");
  if (fav) fav.addEventListener("click", function () { toggleFav(craft.id); });
  const rep = $("detRep");
  if (rep) rep.addEventListener("click", openReport);
  const edit = $("detEdit");
  if (edit) edit.addEventListener("click", function () { closeOv("ovDet"); openForm(craft); });
  const del = $("detDelete");
  if (del) del.addEventListener("click", function () { deleteCraft(craft); });
  if (!preview && craft.status === "published") wireTalk(craft.id);
  bindMagnifiers($("det"));
}

// Stories and comments sit under the post. They are not the backstory,
// and they are not nested in each other. The API returns newest first.
function talkSection(preview, craft) {
  if (preview || craft.status !== "published") return "";
  return (
    '<section class="talk" id="craftTalk">' +
    '<div class="talk-col">' +
    "<h2>Stories</h2>" +
    '<p class="hint">Your own experience with this craft, or a similar one. Separate from the backstory above. No replies. Newest first.</p>' +
    '<ul id="storyList" class="talk-list"></ul>' +
    '<label class="sr" for="storyBody">Your story</label>' +
    '<textarea id="storyBody" rows="3" maxlength="2000" placeholder="What was it like to make or use a craft like this?"></textarea>' +
    '<button type="button" class="b" id="addStory">Add story</button>' +
    "</div>" +
    '<div class="talk-col">' +
    "<h2>Comments</h2>" +
    '<p class="hint">A short note on this post. Not a reply, and not a story. Newest first.</p>' +
    '<ul id="commentList" class="talk-list"></ul>' +
    '<label class="sr" for="commentBody">Your comment</label>' +
    '<textarea id="commentBody" rows="2" maxlength="1000" placeholder="Write a comment…"></textarea>' +
    '<button type="button" class="b" id="addComment">Add comment</button>' +
    "</div></section>"
  );
}

function shortDate(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
}

function renderEntries(listId, rows) {
  const list = $(listId);
  if (!list) return;
  if (!rows.length) {
    list.innerHTML = '<li class="talk-empty">Nothing here yet.</li>';
    return;
  }
  const admin = me && me.is_admin;
  list.innerHTML = rows.map(function (row) {
    const canDelete = row.mine || admin;
    const button = canDelete
      ? ' · <button type="button" class="link" data-delete-entry="' + row.id + '">Delete</button>'
      : "";
    return (
      '<li class="talk-item"><p>' + esc(row.body) + "</p>" +
      '<div class="talk-meta">' + esc(row.author_name) + " · " + esc(shortDate(row.created_at)) +
      button + "</div></li>"
    );
  }).join("");
}

async function loadEntries(craftId, kind, listId) {
  const res = await api("GET", "/api/crafts/" + craftId + "/" + kind);
  if (!res.ok) {
    if (!res.loggedOut) toast(errorText(res.data));
    return;
  }
  renderEntries(listId, res.data || []);
}

async function addEntry(craftId, kind, fieldId, listId) {
  const field = $(fieldId);
  const text = field.value.trim();
  if (!text) {
    toast("Write something first.");
    return;
  }
  const res = await api("POST", "/api/crafts/" + craftId + "/" + kind, { body: text });
  if (!res.ok) {
    if (!res.loggedOut) toast(errorText(res.data));
    return;
  }
  field.value = "";
  await loadEntries(craftId, kind, listId);
}

async function deleteEntry(craftId, kind, entryId, listId, noun) {
  if (!confirm("Delete this " + noun + "?")) return;
  const res = await api("DELETE", "/api/crafts/" + craftId + "/" + kind + "/" + entryId);
  if (!res.ok) {
    if (!res.loggedOut) toast(errorText(res.data));
    return;
  }
  await loadEntries(craftId, kind, listId);
}

function wireTalk(craftId) {
  $("addStory").addEventListener("click", function () {
    addEntry(craftId, "stories", "storyBody", "storyList");
  });
  $("addComment").addEventListener("click", function () {
    addEntry(craftId, "comments", "commentBody", "commentList");
  });
  $("storyList").addEventListener("click", function (event) {
    const button = event.target.closest("[data-delete-entry]");
    if (!button) return;
    deleteEntry(craftId, "stories", button.getAttribute("data-delete-entry"), "storyList", "story");
  });
  $("commentList").addEventListener("click", function (event) {
    const button = event.target.closest("[data-delete-entry]");
    if (!button) return;
    deleteEntry(craftId, "comments", button.getAttribute("data-delete-entry"), "commentList", "comment");
  });
  loadEntries(craftId, "stories", "storyList");
  loadEntries(craftId, "comments", "commentList");
}

async function openDetail(id) {
  const res = await api("GET", "/api/crafts/" + id);
  if (!res.ok) {
    if (!res.loggedOut) toast(errorText(res.data));
    return;
  }
  await ensureGallery(res.data);
  fillDetail(res.data, false);
  recordVisit("post");
}

function closeOv(id) {
  $(id).classList.remove("open");
  if (id === "ovDet") clearDetailMap();
}

function openReport() {
  $("repText").value = "";
  $("ovRep").classList.add("open");
}

async function submitReport() {
  if (!current) return;
  const details = $("repText").value.trim();
  if (details.length < 3) {
    toast("Please write what is wrong with this post.");
    return;
  }
  const res = await api("POST", "/api/crafts/" + current.id + "/reports", {
    reason: $("repReason").value,
    details: details,
  });
  if (!res.ok) {
    if (!res.loggedOut) toast(errorText(res.data));
    return;
  }
  closeOv("ovRep");
  toast("Thanks, an admin will review it.");
}

async function toggleFav(id) {
  const res = await api("POST", "/api/crafts/" + id + "/favorite");
  if (!res.ok) {
    if (!res.loggedOut) toast(errorText(res.data));
    return;
  }
  const inList = crafts.find(function (craft) { return craft.id === id; });
  if (inList) inList.favorited = res.data.favorited;
  if (current && current.id === id) current.favorited = res.data.favorited;
  if (view === "favs") await loadCrafts();
  else renderGrid();
  if (current && current.id === id && $("ovDet").classList.contains("open")) fillDetail(current, false);
}

async function deleteCraft(craft) {
  if (!confirm("Delete “" + craft.title + "”? This can't be undone.")) return;
  const res = await api("DELETE", "/api/crafts/" + craft.id);
  if (!res.ok) {
    if (!res.loggedOut) toast(errorText(res.data));
    return;
  }
  closeOv("ovDet");
  toast("Post deleted.");
  await loadCrafts();
  refreshDraftCount();
}

async function refreshDraftCount() {
  const res = await api("GET", "/api/crafts?mine=true&status=draft");
  // Leading space so the header reads "My drafts 2" and stays "My drafts" at zero.
  const text = res.ok && res.data.length ? " " + res.data.length : "";
  document.querySelectorAll(".draft-count").forEach(function (el) {
    el.textContent = text;
  });
}

function go(next) {
  view = next;
  const pages = { home: "browse", mine: "mine", drafts: "drafts", favs: "favorites" };
  recordVisit(pages[next] || "browse");
  show("home");
  loadCrafts();
}

function renderSelectors() {
  $("catSel").innerHTML = categories
    .map(function (name) {
      const on = name === selectedCategory ? " on" : "";
      return '<button type="button" class="chip' + on + '" data-cat="' + esc(name) + '">' + esc(name) + "</button>";
    })
    .join("");
  $("tagSel").innerHTML = tags
    .map(function (name) {
      const on = selectedTags.indexOf(name) >= 0 ? " on" : "";
      return '<button type="button" class="chip' + on + '" data-tag="' + esc(name) + '">#' + esc(name) + "</button>";
    })
    .join("");
}

function setField(id, value) {
  $(id).value = value || "";
}

function clearFormPhotos() {
  formPhotos.forEach(function (photo) {
    if (photo.src && photo.src.indexOf("blob:") === 0) URL.revokeObjectURL(photo.src);
  });
  formPhotos = [];
  removedPhotoIds = [];
}

function isPhotoFile(file) {
  const type = (file.type || "").toLowerCase();
  if (type === "image/jpeg" || type === "image/png" || type === "image/webp") return true;
  return /\.(jpe?g|png|webp)$/i.test(file.name || "");
}

function addFiles(fileList) {
  const files = Array.prototype.slice.call(fileList || []);
  let toldMax = false;
  files.forEach(function (file) {
    if (formPhotos.length >= MAX_PHOTOS) {
      if (!toldMax) toast("A post can have at most 7 photos.");
      toldMax = true;
      return;
    }
    if (!isPhotoFile(file)) {
      toast((file.name || "That file") + " is not a jpeg, png, or webp.");
      return;
    }
    if (!file.size) {
      toast((file.name || "That file") + " is empty.");
      return;
    }
    if (file.size > MAX_PHOTO_BYTES) {
      toast((file.name || "That file") + " is larger than 2 MB.");
      return;
    }
    formPhotos.push({
      key: photoKey++,
      id: null,
      file: file,
      src: URL.createObjectURL(file),
    });
  });
  renderPhotoList();
  $("fPhotos").classList.remove("err");
}

function renderPhotoList() {
  const list = $("photoList");
  if (!formPhotos.length) {
    list.innerHTML = "";
    return;
  }
  list.innerHTML = formPhotos
    .map(function (photo, index) {
      const cover = index === 0 ? '<span class="hint">Cover</span>' : "";
      const up = index === 0 ? "" : '<button type="button" class="b" data-up="' + photo.key + '">Move up</button>';
      const frame = photo.src
        ? '<div class="zoombox"><img alt="Photo ' + (index + 1) + '" src="' + esc(photo.src) + '"></div>'
        : '<div class="zoombox"></div>';
      return (
        '<div class="thumb">' + frame +
        '<div class="thumb-actions">' + cover + up +
        '<button type="button" class="b" data-remove="' + photo.key + '">Remove</button></div></div>'
      );
    })
    .join("");
  bindMagnifiers(list);
}

function movePhoto(key) {
  const index = formPhotos.findIndex(function (photo) { return photo.key === key; });
  if (index <= 0) return;
  const previous = formPhotos[index - 1];
  formPhotos[index - 1] = formPhotos[index];
  formPhotos[index] = previous;
  renderPhotoList();
}

function removePhoto(key) {
  const index = formPhotos.findIndex(function (photo) { return photo.key === key; });
  if (index < 0) return;
  const photo = formPhotos[index];
  if (photo.id) removedPhotoIds.push(photo.id);
  if (photo.src && photo.src.indexOf("blob:") === 0) URL.revokeObjectURL(photo.src);
  formPhotos.splice(index, 1);
  renderPhotoList();
}

async function deleteRemoved(craftId) {
  const pending = removedPhotoIds.slice();
  for (let i = 0; i < pending.length; i++) {
    const res = await api("DELETE", "/api/crafts/" + craftId + "/images/" + pending[i]);
    if (!res.ok && res.status !== 404) return res;
    removedPhotoIds = removedPhotoIds.filter(function (id) { return id !== pending[i]; });
  }
  return { ok: true };
}

async function uploadNew(craftId) {
  for (let i = 0; i < formPhotos.length; i++) {
    const photo = formPhotos[i];
    if (photo.id) continue;
    const form = new FormData();
    form.append("file", photo.file, photo.file.name || "photo");
    const res = await apiUpload("/api/crafts/" + craftId + "/images", form);
    if (!res.ok) return res;
    photo.id = res.data.id;
    photo.file = null;
  }
  return { ok: true };
}

async function syncPhotos(craftId) {
  // Upload before delete unless that would pass 7. Replacing the only
  // photo of a published post uploads the new one first, so the post
  // never tries to drop its last photo.
  const onServer = formPhotos.filter(function (photo) { return photo.id; }).length + removedPhotoIds.length;
  const adding = formPhotos.filter(function (photo) { return !photo.id; }).length;
  let res;
  if (onServer + adding > MAX_PHOTOS) {
    res = await deleteRemoved(craftId);
    if (!res.ok) return res;
    res = await uploadNew(craftId);
    if (!res.ok) return res;
  } else {
    res = await uploadNew(craftId);
    if (!res.ok) return res;
    res = await deleteRemoved(craftId);
    if (!res.ok) return res;
  }
  const ids = formPhotos.map(function (photo) { return photo.id; }).filter(function (id) { return id != null; });
  if (!ids.length) return { ok: true };
  return api("PUT", "/api/crafts/" + craftId + "/images/order", { ids: ids });
}

async function loadFormPhotos(craft) {
  clearFormPhotos();
  const images = (craft.images || []).slice().sort(function (a, b) {
    return a.position - b.position;
  });
  for (let i = 0; i < images.length; i++) {
    formPhotos.push({
      key: photoKey++,
      id: images[i].id,
      file: null,
      src: await fetchBlobUrl(images[i].url),
    });
  }
  renderPhotoList();
}

async function openForm(craft) {
  // Ask again so a name an admin just approved is on the picker.
  await loadMeta();
  await loadCategoryFieldCatalog();
  document.querySelectorAll("#vForm .f").forEach(function (field) { field.classList.remove("err"); });
  $("formErrors").className = "form-errors hide";
  $("formErrors").textContent = "";
  if (craft) {
    editingId = craft.id;
    editingStatus = craft.status;
    selectedCategory = craft.category || "";
    selectedTags = (craft.tags || []).slice();
    setField("iTitle", craft.title);
    setField("iDesc", craft.description);
    setField("iPhoto", craft.image_url);
    setField("iHeight", craft.height);
    setField("iWidth", craft.width);
    setField("iDepth", craft.depth);
    setField("iDiameter", craft.diameter);
    setField("iUnit", craft.unit);
    setField("iPattern", craft.pattern);
    setField("iYoutube", craft.youtube_url);
    const legacy = craft.dimensions && !hasStructuredSize(craft);
    $("dimLegacy").textContent = legacy
      ? "Saved size text: " + craft.dimensions + ". Enter height and width, or a diameter, before publishing again."
      : "";
    setField("iCol", craft.colors);
    setField("iTools", craft.tools);
    setField("iBack", craft.backstory);
    setField("iCustom", craft.note);
    setField("iLoc", craft.location_text);
    setField("iLat", craft.latitude == null ? "" : craft.latitude);
    setField("iLng", craft.longitude == null ? "" : craft.longitude);
    chooseLocationMode(craft.location_mode === "area" ? "area" : "pin");
    setRadius(craft.radius_km == null ? 10 : craft.radius_km);
    $("formHeading").textContent = craft.status === "draft" ? "Edit draft" : "Edit craft";
    $("draftNote").textContent = craft.status === "draft" ? "Editing a draft" : "Editing your post";
    await loadFormPhotos(craft);
    Parts.fill(craft.parts || []);
  } else {
    editingId = null;
    editingStatus = null;
    clearFormPhotos();
    renderPhotoList();
    selectedCategory = "";
    selectedTags = [];
    ["iTitle", "iDesc", "iPhoto", "iHeight", "iWidth", "iDepth", "iDiameter", "iPattern", "iYoutube", "iCol", "iTools", "iBack", "iCustom", "iLoc", "iLat", "iLng"].forEach(function (id) {
      $(id).value = "";
    });
    $("iUnit").value = "";
    $("dimLegacy").textContent = "";
    $("formHeading").textContent = "New Craft Post";
    $("draftNote").textContent = "Not saved yet";
    chooseLocationMode("pin");
    setRadius(10);
    Parts.clear();
  }
  $("proposeCat").value = "";
  $("proposeTag").value = "";
  const admin = me && me.is_admin;
  const hint = admin
    ? "You are an admin, so this name is added to the official list immediately."
    : "A new name stays pending until an admin approves it. It cannot be picked before that.";
  $("catProposeHint").textContent = hint;
  $("tagProposeHint").textContent = hint;
  $("proposeCatBtn").textContent = admin ? "Add" : "Propose";
  $("proposeTagBtn").textContent = admin ? "Add" : "Propose";
  seedCategoryFields(craft || null);
  renderSelectors();
  Colors.refresh();
  show("form");
  setNav(false);
  ensureFormMap();
  recordVisit("form");
}

function numOrNull(raw) {
  if (raw.trim() === "") return null;
  const n = Number(raw);
  return Number.isFinite(n) ? n : NaN;
}

function readForm(status) {
  const lat = numOrNull($("iLat").value);
  const lng = numOrNull($("iLng").value);
  const point = lat != null && lng != null && !Number.isNaN(lat) && !Number.isNaN(lng);
  // No point yet: do not send a mode. The place name can still be published.
  const mode = point ? locationMode() : null;
  return {
    title: $("iTitle").value.trim(),
    description: $("iDesc").value.trim(),
    image_url: $("iPhoto").value.trim(),
    category: selectedCategory,
    category_fields: readCategoryFields(),
    tags: selectedTags.slice(),
    height: readMeasure("iHeight"),
    width: readMeasure("iWidth"),
    depth: readMeasure("iDepth"),
    diameter: readMeasure("iDiameter"),
    unit: $("iUnit").value,
    pattern: $("iPattern").value.trim(),
    youtube_url: $("iYoutube").value.trim(),
    colors: $("iCol").value.trim(),
    tools: $("iTools").value.trim(),
    backstory: $("iBack").value.trim(),
    note: $("iCustom").value.trim(),
    location_text: $("iLoc").value.trim(),
    latitude: lat,
    longitude: lng,
    location_mode: mode,
    radius_km: mode === "area" ? radiusKm() : null,
    parts: Parts.read(),
    status: status,
  };
}

function highlight(status, body) {
  const publish = status === "published";
  const photosOk = !publish || formPhotos.length > 0;
  const urlOk = !body.image_url || /^https?:\/\//i.test(body.image_url);
  $("photoErr").textContent = !photosOk
    ? "Add at least one photo before publishing."
    : "A photo link should start with http:// or https://.";
  const checks = [
    ["fTitle", !!body.title],
    ["fDesc", !publish || !!body.description],
    ["fPhotos", photosOk && urlOk],
    ["fCat", !publish || !!body.category],
    ["fTags", !publish || body.tags.length > 0],
    ["fDim", sizeIsOk(body, publish)],
    ["fYoutube", !body.youtube_url || !!youtubeIdFromUrl(body.youtube_url)],
    ["fCol", !publish || !!body.colors],
    ["fTools", !publish || !!body.tools],
    ["fBack", !publish || !!body.backstory],
    ["fLoc", !publish || !!body.location_text],
    ["fParts", (body.parts || []).every(function (part) { return part.name; })],
  ];
  const dimError = document.querySelector("#fDim .errmsg");
  const badNumber = [body.height, body.width, body.depth, body.diameter].some(function (n) {
    return Number.isNaN(n);
  });
  if (dimError) {
    dimError.textContent = badNumber
      ? "Use a number greater than zero, or leave the box empty."
      : "Add height and width, or a diameter, and pick a unit. Use a number greater than zero.";
  }
  let ok = true;
  checks.forEach(function (pair) {
    const bad = !pair[1];
    $(pair[0]).classList.toggle("err", bad);
    if (bad) ok = false;
  });
  if (Number.isNaN(body.latitude) || Number.isNaN(body.longitude)) {
    ok = false;
    showFormErrors("Latitude and longitude need to be numbers, or left empty.");
  }
  return ok;
}

function showFormErrors(message) {
  const box = $("formErrors");
  box.textContent = message;
  box.classList.remove("hide");
}

async function save(status) {
  const body = readForm(status);
  if (Number.isNaN(body.latitude) || Number.isNaN(body.longitude)) {
    showFormErrors("Latitude and longitude need to be numbers, or left empty.");
    return;
  }
  if (!highlight(status, body)) {
    const bad = document.querySelector("#vForm .f.err");
    if (bad) bad.scrollIntoView({ block: "center" });
    toast(status === "draft" && !body.title ? "A draft still needs a title." : "Please fix the highlighted fields.");
    return;
  }

  // The words are saved first. Photos are uploaded onto that row. Publish
  // is a second save, once the photo rows exist. Editing a post that is
  // already published does not turn it into a draft on the way.
  const keepPublished = editingId && editingStatus === "published" && status === "published";
  if (!editingId) {
    const created = await api("POST", "/api/crafts", readForm("draft"));
    if (!created.ok) {
      if (!created.loggedOut) {
        showFormErrors(errorText(created.data));
        toast("The server rejected the post.");
      }
      return;
    }
    editingId = created.data.id;
    editingStatus = "draft";
  } else if (!keepPublished) {
    const drafted = await api("PUT", "/api/crafts/" + editingId, readForm("draft"));
    if (!drafted.ok) {
      if (!drafted.loggedOut) {
        showFormErrors(errorText(drafted.data));
        toast("The server rejected the post.");
      }
      return;
    }
    editingStatus = "draft";
  }

  const synced = await syncPhotos(editingId);
  if (!synced.ok) {
    if (!synced.loggedOut) {
      showFormErrors(errorText(synced.data));
      toast("A photo was not saved.");
    }
    return;
  }

  if (status === "draft") {
    $("formErrors").classList.add("hide");
    $("draftNote").textContent = "Saved as draft just now";
    $("formHeading").textContent = "Edit draft";
    // The button is at the bottom. Scroll up so the new heading is visible.
    window.scrollTo(0, 0);
    toast("Draft saved — find it under your name, My drafts.");
    refreshDraftCount();
    return;
  }

  const published = await api("PUT", "/api/crafts/" + editingId, readForm("published"));
  if (!published.ok) {
    if (!published.loggedOut) {
      showFormErrors(errorText(published.data));
      toast("The server rejected the post.");
      if (editingStatus !== "published") {
        $("draftNote").textContent = "Saved as draft — publishing was rejected";
        $("formHeading").textContent = "Edit draft";
      }
    }
    return;
  }
  editingStatus = "published";
  $("formErrors").classList.add("hide");
  chip = "All";
  $("q").value = "";
  renderChips();
  toast("Your craft is published!");
  go("home");
  refreshDraftCount();
}

function preview() {
  const body = readForm("published");
  if (Number.isNaN(body.latitude)) body.latitude = null;
  if (Number.isNaN(body.longitude)) body.longitude = null;
  // Preview matches what other people will see. An area is the circle only.
  const area = body.location_mode === "area";
  const srcs = formPhotos.map(function (photo) { return photo.src; }).filter(Boolean);
  if (!srcs.length) {
    const link = httpImage(body.image_url);
    if (link) srcs.push(link);
  }
  fillDetail(
    {
      title: body.title || "Untitled",
      description: body.description,
      image_url: body.image_url,
      _srcs: srcs,
      coverSrc: srcs[0] || "",
      category: body.category,
      category_fields: categoryFieldsForPreview(body.category, body.category_fields),
      tags: body.tags,
      dimensions: "",
      height: Number.isNaN(body.height) ? null : body.height,
      width: Number.isNaN(body.width) ? null : body.width,
      depth: Number.isNaN(body.depth) ? null : body.depth,
      diameter: Number.isNaN(body.diameter) ? null : body.diameter,
      unit: body.unit,
      pattern: body.pattern,
      youtube_url: body.youtube_url,
      youtube_id: youtubeIdFromUrl(body.youtube_url),
      colors: body.colors,
      tools: body.tools,
      backstory: body.backstory,
      note: body.note,
      parts: body.parts,
      location_text: body.location_text,
      location_mode: body.location_mode,
      radius_km: body.radius_km,
      latitude: area ? null : body.latitude,
      longitude: area ? null : body.longitude,
      circle_latitude: area ? body.latitude : null,
      circle_longitude: area ? body.longitude : null,
      card_height: 260,
      author_name: me ? me.display_name : "",
      status: "published",
      owner: true,
      favorited: false,
    },
    true
  );
}

async function boot() {
  if (!token) {
    recordVisit("landing");
    showLanding();
    return;
  }
  const res = await api("GET", "/api/auth/me");
  if (!res.ok) {
    if (!res.loggedOut) showLanding(errorText(res.data));
    return;
  }
  me = res.data;
  await enterApp();
}

$("logo").addEventListener("click", function () { if (token) go("home"); });
$("nBrowse").addEventListener("click", function () { go("home"); });
$("nMine").addEventListener("click", function () { go("mine"); });
$("nDrafts").addEventListener("click", function () { go("drafts"); });
$("nNew").addEventListener("click", function () { openForm(null); });
$("mMine").addEventListener("click", function () { $("menu").classList.remove("open"); go("mine"); });
$("mDrafts").addEventListener("click", function () { $("menu").classList.remove("open"); go("drafts"); });
$("mFavs").addEventListener("click", function () { $("menu").classList.remove("open"); go("favs"); });
$("mProposals").addEventListener("click", function () { openProposals(); });
$("mReports").addEventListener("click", function () { openReports(); });
$("mAnalytics").addEventListener("click", function () { openAnalytics(); });
$("mLogout").addEventListener("click", async function () {
  $("menu").classList.remove("open");
  await api("POST", "/api/auth/logout");
  clearSession();
  // Register hides the login form. Logging out should bring that form back.
  setAuthMode(false);
  showLanding();
  recordVisit("landing");
});
$("userBtn").addEventListener("click", function (event) {
  event.stopPropagation();
  $("menu").classList.toggle("open");
});
document.addEventListener("click", function () { $("menu").classList.remove("open"); });

$("searchForm").addEventListener("submit", function (event) {
  event.preventDefault();
  if (view !== "home") view = "home";
  loadCrafts();
});
$("q").addEventListener("input", function () {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(function () {
    if (view === "home") loadCrafts();
  }, 250);
});

$("chips").addEventListener("click", function (event) {
  const button = event.target.closest("[data-chip]");
  if (!button) return;
  const name = button.getAttribute("data-chip");
  chip = name === chip && name !== "All" ? "All" : name;
  renderChips();
  loadCrafts();
});

function openCard(card) {
  // Drafts open in the same popup as published posts. The server returns
  // 404 if the draft is not yours, so the page does not keep a second path.
  openDetail(Number(card.getAttribute("data-id")));
}

$("grid").addEventListener("click", function (event) {
  const fav = event.target.closest("[data-fav]");
  if (fav) {
    toggleFav(Number(fav.getAttribute("data-fav")));
    return;
  }
  const card = event.target.closest(".card");
  if (card) openCard(card);
});
$("grid").addEventListener("keydown", function (event) {
  if (event.key !== "Enter" && event.key !== " ") return;
  const card = event.target.closest(".card");
  if (!card || event.target.closest("[data-fav]")) return;
  event.preventDefault();
  openCard(card);
});

document.addEventListener("error", function (event) {
  if (event.target && event.target.tagName === "IMG") event.target.classList.add("bad");
}, true);

$("catSel").addEventListener("click", function (event) {
  const button = event.target.closest("[data-cat]");
  if (!button) return;
  const name = button.getAttribute("data-cat");
  selectedCategory = selectedCategory === name ? "" : name;
  renderSelectors();
  $("fCat").classList.remove("err");
});
$("tagSel").addEventListener("click", function (event) {
  const button = event.target.closest("[data-tag]");
  if (!button) return;
  const name = button.getAttribute("data-tag");
  const index = selectedTags.indexOf(name);
  if (index >= 0) selectedTags.splice(index, 1);
  else selectedTags.push(name);
  renderSelectors();
  $("fTags").classList.remove("err");
});

$("locMode").addEventListener("change", function () { syncFormMap(true); });
$("iRadius").addEventListener("input", function () {
  setRadius(Number($("iRadius").value));
  syncFormMap(true);
});
$("iRadiusNum").addEventListener("change", function () {
  setRadius(radiusKm());
  syncFormMap(true);
});
$("iLat").addEventListener("change", function () { syncFormMap(true); });
$("iLng").addEventListener("change", function () { syncFormMap(true); });
$("iLoc").addEventListener("input", function () {
  $("fLoc").classList.remove("err");
});

function statusLabel(status) {
  if (status === "official") return "Approved";
  if (status === "rejected") return "Rejected";
  return "Pending";
}

async function propose(kind) {
  const input = $(kind === "tag" ? "proposeTag" : "proposeCat");
  const name = input.value.trim();
  if (!name) {
    toast(kind === "tag" ? "Type a tag first." : "Type a category first.");
    return;
  }
  const res = await api("POST", "/api/proposals", { kind: kind, name: name });
  if (!res.ok) {
    if (!res.loggedOut) toast(errorText(res.data));
    return;
  }
  input.value = "";
  if (res.data.status === "official") {
    await loadMeta();
    if (kind === "category") selectedCategory = res.data.name;
    else if (selectedTags.indexOf(res.data.name) < 0) selectedTags.push(res.data.name);
    renderSelectors();
    renderChips();
    toast(res.data.name + " is on the official list.");
    return;
  }
  toast(res.data.name + " is pending until an admin approves it.");
}

async function openProposals() {
  $("menu").classList.remove("open");
  const admin = me && me.is_admin;
  const path = admin ? "/api/proposals?status=pending" : "/api/proposals";
  const res = await api("GET", path);
  if (!res.ok) {
    if (!res.loggedOut) toast(errorText(res.data));
    return;
  }
  $("proposalHeading").textContent = admin ? "Tag and category proposals" : "My proposals";
  $("proposalSub").textContent = admin
    ? "Approve a proposal to put it on the official list. Reject it to leave it off. An official name stays, because posts already use that text."
    : "A proposal stays pending until an admin approves it. Until then it cannot be picked on a post.";
  const rows = res.data || [];
  const empty = $("proposalEmpty");
  if (!rows.length) {
    $("proposalList").innerHTML = "";
    empty.textContent = admin
      ? "Nothing is waiting for review."
      : "You have not proposed a tag or category yet.";
    empty.classList.remove("hide");
  } else {
    empty.classList.add("hide");
    $("proposalList").innerHTML = rows
      .map(function (row) {
        const kind = row.kind === "tag" ? "Tag" : "Category";
        const who = row.proposed_by ? " · " + esc(row.proposed_by) : "";
        let actions = '<span class="status">' + esc(statusLabel(row.status)) + "</span>";
        if (admin && row.status === "pending") {
          actions =
            "<span>" +
            '<button type="button" class="b pri" data-approve="' + row.id + '">Approve</button>' +
            '<button type="button" class="b" data-reject="' + row.id + '">Reject</button>' +
            "</span>";
        }
        return (
          '<div class="proposal"><div><strong>' + esc(kind) + ":</strong> " + esc(row.name) + who + "</div>" +
          actions + "</div>"
        );
      })
      .join("");
  }
  show("proposals");
  setNav(false);
  recordVisit("proposals");
}

async function decide(id, action) {
  const res = await api("POST", "/api/proposals/" + id + "/" + action);
  if (!res.ok) {
    if (!res.loggedOut) toast(errorText(res.data));
    return;
  }
  await loadMeta();
  renderChips();
  toast(action === "approve" ? "Approved. It can be picked on a post now." : "Rejected. It stays off the list.");
  openProposals();
}

$("proposeCatBtn").addEventListener("click", function () { propose("category"); });
$("proposeTagBtn").addEventListener("click", function () { propose("tag"); });
$("proposeCat").addEventListener("keydown", function (event) {
  if (event.key === "Enter") { event.preventDefault(); propose("category"); }
});
$("proposeTag").addEventListener("keydown", function (event) {
  if (event.key === "Enter") { event.preventDefault(); propose("tag"); }
});
$("proposalList").addEventListener("click", function (event) {
  const approve = event.target.closest("[data-approve]");
  if (approve) { decide(approve.getAttribute("data-approve"), "approve"); return; }
  const reject = event.target.closest("[data-reject]");
  if (reject) decide(reject.getAttribute("data-reject"), "reject");
});

function fillReportRows(rows) {
  const empty = $("reportEmpty");
  if (!rows.length) {
    $("reportList").innerHTML = "";
    empty.classList.remove("hide");
    return;
  }
  empty.classList.add("hide");
  $("reportList").innerHTML = rows
    .map(function (row) {
      return (
        '<div class="report-row"><div><strong>' + esc(row.craft_title) + "</strong>" +
        " · " + esc(row.reporter_name) +
        '<div class="status">' + esc(row.reason) + " — " + esc(row.details) + "</div></div>" +
        "<span>" +
        '<button type="button" class="b" data-dismiss="' + row.id + '">Dismiss</button>' +
        '<button type="button" class="b" data-hide="' + row.id + '">Hide post</button>' +
        "</span></div>"
      );
    })
    .join("");
}

function fillHiddenRows(rows) {
  const empty = $("hiddenEmpty");
  if (!rows.length) {
    $("hiddenList").innerHTML = "";
    empty.classList.remove("hide");
    return;
  }
  empty.classList.add("hide");
  $("hiddenList").innerHTML = rows
    .map(function (row) {
      return (
        '<div class="report-row"><div><strong>' + esc(row.title) + "</strong>" +
        " · " + esc(row.author_name) +
        '<div class="status">Hidden</div></div>' +
        "<span>" +
        '<button type="button" class="b pri" data-restore="' + row.id + '">Restore</button>' +
        '<button type="button" class="b" data-delete-hidden="' + row.id + '">Delete</button>' +
        "</span></div>"
      );
    })
    .join("");
}

async function openReports() {
  $("menu").classList.remove("open");
  const reports = await api("GET", "/api/admin/reports");
  if (!reports.ok) {
    if (!reports.loggedOut) toast(errorText(reports.data));
    return;
  }
  const hidden = await api("GET", "/api/admin/hidden");
  if (!hidden.ok) {
    if (!hidden.loggedOut) toast(errorText(hidden.data));
    return;
  }
  fillReportRows(reports.data || []);
  fillHiddenRows(hidden.data || []);
  show("reports");
  setNav(false);
  recordVisit("reports");
}

async function reviewReport(id, action) {
  if (action === "hide" && !confirm("Hide this post? It leaves the feed until you restore it.")) return;
  const res = await api("POST", "/api/admin/reports/" + id + "/" + action);
  if (!res.ok) {
    if (!res.loggedOut) toast(errorText(res.data));
    return;
  }
  toast(action === "hide" ? "Post hidden." : "Report dismissed.");
  openReports();
}

async function moderateHidden(id, action) {
  if (action === "delete" && !confirm("Delete this post? This can't be undone.")) return;
  const res = action === "delete"
    ? await api("DELETE", "/api/admin/crafts/" + id)
    : await api("POST", "/api/admin/crafts/" + id + "/restore");
  if (!res.ok) {
    if (!res.loggedOut) toast(errorText(res.data));
    return;
  }
  toast(action === "delete" ? "Post deleted." : "Post restored.");
  openReports();
}

$("reportList").addEventListener("click", function (event) {
  const dismiss = event.target.closest("[data-dismiss]");
  if (dismiss) { reviewReport(dismiss.getAttribute("data-dismiss"), "dismiss"); return; }
  const hide = event.target.closest("[data-hide]");
  if (hide) reviewReport(hide.getAttribute("data-hide"), "hide");
});
$("hiddenList").addEventListener("click", function (event) {
  const restore = event.target.closest("[data-restore]");
  if (restore) { moderateHidden(restore.getAttribute("data-restore"), "restore"); return; }
  const remove = event.target.closest("[data-delete-hidden]");
  if (remove) moderateHidden(remove.getAttribute("data-delete-hidden"), "delete");
});

function drawTrafficChart(days) {
  // Thirty points. x is the day, y is the count. Three polylines, no library.
  const width = 640;
  const height = 240;
  const left = 40;
  const right = 16;
  const top = 16;
  const bottom = 32;
  const innerW = width - left - right;
  const innerH = height - top - bottom;
  let peak = 1;
  days.forEach(function (day) {
    peak = Math.max(peak, day.visits, day.new_users, day.new_posts);
  });

  function xAt(index) {
    if (days.length < 2) return left;
    return left + (index / (days.length - 1)) * innerW;
  }

  function yAt(value) {
    return top + innerH - (value / peak) * innerH;
  }

  function points(key) {
    return days
      .map(function (day, index) {
        return xAt(index).toFixed(1) + "," + yAt(day[key]).toFixed(1);
      })
      .join(" ");
  }

  const grid = [0, peak].concat(peak > 2 ? [Math.round(peak / 2)] : []);
  let marks = "";
  grid.forEach(function (value) {
    const y = yAt(value).toFixed(1);
    marks +=
      '<line x1="' + left + '" y1="' + y + '" x2="' + (width - right) + '" y2="' + y + '" stroke="var(--line)" />' +
      '<text x="' + (left - 6) + '" y="' + (Number(y) + 4) + '" text-anchor="end" font-size="11" fill="var(--walnut)">' + value + "</text>";
  });
  days.forEach(function (day, index) {
    if (index % 5 !== 0 && index !== days.length - 1) return;
    const label = /^\d{4}-\d{2}-\d{2}$/.test(String(day.date)) ? String(day.date).slice(5) : "";
    marks +=
      '<text x="' + xAt(index).toFixed(1) + '" y="' + (height - 8) + '" text-anchor="middle" font-size="11" fill="var(--walnut)">' + label + "</text>";
  });

  const lines = [
    ["visits", "var(--clay)", ""],
    ["new_users", "var(--sage)", ' stroke-dasharray="6 4"'],
    ["new_posts", "var(--walnut)", ' stroke-dasharray="2 3"'],
  ];
  const series = lines
    .map(function (line) {
      return (
        '<polyline fill="none" stroke="' + line[1] + '" stroke-width="2"' + line[2] +
        ' points="' + points(line[0]) + '" />'
      );
    })
    .join("");

  $("analyticsChart").innerHTML =
    '<svg viewBox="0 0 ' + width + " " + height + '" role="img" aria-label="Activity per day for the last 30 days">' +
    "<title>Visits, new users, and new published posts per day</title>" +
    marks + series + "</svg>";
}

async function openAnalytics() {
  $("menu").classList.remove("open");
  if (!me || !me.is_admin) {
    toast("Only an admin can see traffic numbers.");
    return;
  }
  // Count this view before reading, so the table includes it.
  await recordVisit("analytics");
  const res = await api("GET", "/api/admin/analytics");
  if (!res.ok) {
    if (!res.loggedOut) toast(errorText(res.data));
    return;
  }
  const rows = [
    ["Visits", res.data.visits],
    ["New users", res.data.new_users],
    ["New published posts", res.data.new_posts],
  ];
  $("analyticsBody").innerHTML = rows
    .map(function (row) {
      const counts = row[1];
      const max = Math.max(counts.total, counts.last_7_days, counts.last_30_days, 1);
      function cell(value) {
        const width = Math.round((value / max) * 100);
        return (
          "<td>" + value +
          '<span class="abar-track"><span class="abar" style="width:' + width + '%"></span></span></td>'
        );
      }
      return "<tr><th>" + row[0] + "</th>" + cell(counts.total) + cell(counts.last_7_days) + cell(counts.last_30_days) + "</tr>";
    })
    .join("");
  drawTrafficChart(res.data.days || []);
  $("analyticsNote").textContent = "The graph is one UTC day per point, including days with nothing to count. Drafts and hidden posts are not counted. The API counter is a separate demo and is not included.";
  show("analytics");
  setNav(false);
}

$("saveDraft").addEventListener("click", function () { save("draft"); });
$("publishBtn").addEventListener("click", function () { save("published"); });
$("previewBtn").addEventListener("click", preview);

$("photoPick").addEventListener("click", function (event) {
  event.stopPropagation();
  $("photoInput").click();
});
$("photoDrop").addEventListener("click", function (event) {
  if (event.target.closest("button")) return;
  $("photoInput").click();
});
$("photoDrop").addEventListener("keydown", function (event) {
  if (event.key !== "Enter" && event.key !== " ") return;
  event.preventDefault();
  $("photoInput").click();
});
$("photoInput").addEventListener("change", function () {
  addFiles($("photoInput").files);
  $("photoInput").value = "";
});
["dragenter", "dragover"].forEach(function (name) {
  $("photoDrop").addEventListener(name, function (event) {
    event.preventDefault();
    $("photoDrop").classList.add("over");
  });
});
$("photoDrop").addEventListener("dragleave", function () {
  $("photoDrop").classList.remove("over");
});
$("photoDrop").addEventListener("drop", function (event) {
  event.preventDefault();
  $("photoDrop").classList.remove("over");
  addFiles(event.dataTransfer.files);
});
document.addEventListener("dragover", function (event) {
  if (event.dataTransfer && Array.prototype.indexOf.call(event.dataTransfer.types, "Files") >= 0) {
    event.preventDefault();
  }
});
document.addEventListener("drop", function (event) {
  if (event.dataTransfer && Array.prototype.indexOf.call(event.dataTransfer.types, "Files") >= 0) {
    event.preventDefault();
  }
});
$("photoList").addEventListener("click", function (event) {
  const up = event.target.closest("[data-up]");
  if (up) {
    movePhoto(Number(up.getAttribute("data-up")));
    return;
  }
  const remove = event.target.closest("[data-remove]");
  if (remove) removePhoto(Number(remove.getAttribute("data-remove")));
});

$("loginForm").addEventListener("submit", async function (event) {
  event.preventDefault();
  const res = await api("POST", "/api/auth/login", {
    email: $("loginEmail").value.trim(),
    password: $("loginPassword").value,
  });
  if (!res.ok) {
    showLanding(errorText(res.data));
    return;
  }
  saveSession(res.data);
  await enterApp();
  toast("Welcome back!");
});

$("registerForm").addEventListener("submit", async function (event) {
  event.preventDefault();
  const res = await api("POST", "/api/auth/register", {
    email: $("regEmail").value.trim(),
    password: $("regPassword").value,
    display_name: $("regName").value.trim(),
  });
  if (!res.ok) {
    showLanding(errorText(res.data));
    return;
  }
  $("regPassword").value = "";
  $("loginEmail").value = $("regEmail").value.trim();
  $("loginPassword").value = "";
  setAuthMode(false);
  showLandingNote(res.data.message || "Check your email for a verification link.");
});

$("showRegister").addEventListener("click", function () {
  const registering = $("registerForm").classList.contains("hide");
  setAuthMode(registering);
});

$("resendVerify").addEventListener("click", async function () {
  const email = $("loginEmail").value.trim();
  if (!email) {
    showLanding("Enter your email, then ask for another verification email.");
    return;
  }
  const res = await api("POST", "/api/auth/resend-verification", { email: email });
  if (!res.ok) {
    showLanding(errorText(res.data));
    return;
  }
  showLandingNote(res.data.message || "A new verification email was sent.");
});

$("ovDet").addEventListener("click", function (event) {
  if (event.target === $("ovDet")) closeOv("ovDet");
});
$("ovRep").addEventListener("click", function (event) {
  if (event.target === $("ovRep")) closeOv("ovRep");
});
$("closeRep").addEventListener("click", function () { closeOv("ovRep"); });
$("cancelRep").addEventListener("click", function () { closeOv("ovRep"); });
$("submitRep").addEventListener("click", submitReport);

document.addEventListener("keydown", function (event) {
  if (event.key === "Escape") {
    closeOv("ovDet");
    closeOv("ovRep");
    $("menu").classList.remove("open");
  }
});

boot();
