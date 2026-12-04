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
  $("vLanding").className = which === "landing" ? "" : "hide";
  $("hdr").className = which === "landing" ? "hide" : "";
  window.scrollTo(0, 0);
}

function showLanding(message) {
  show("landing");
  const err = $("landingError");
  if (message) {
    err.textContent = message;
    err.classList.remove("hide");
  } else {
    err.textContent = "";
    err.classList.add("hide");
  }
}

function setAuthMode(registering) {
  $("loginForm").className = registering ? "hide" : "";
  $("registerForm").className = registering ? "" : "hide";
  $("showRegister").textContent = registering ? "Back to log in" : "Register";
  $("landingError").classList.add("hide");
}

async function enterApp() {
  $("userBtn").textContent = me.display_name + " ▾";
  $("mReports").className = me && me.is_admin ? "" : "hide";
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
  renderGrid();
}

function photoHtml(craft, tall) {
  const height = tall ? Math.max((craft.card_height || 240) + 80, 360) : craft.card_height || 220;
  const alt = esc(craft.title) + (tall ? " — photo" : "");
  let img = "";
  if (craft.image_url && /^https?:\/\//i.test(craft.image_url)) {
    img = '<img alt="' + alt + '" src="' + esc(craft.image_url) + '">';
  }
  return (
    '<div class="ph" style="height:' + height + 'px">' +
    img +
    '<div class="ic">▧</div><div class="pn">' + esc(craft.title) + (tall ? " — photo" : "") + "</div></div>"
  );
}

function renderGrid() {
  if (!crafts.length) {
    $("grid").innerHTML = '<div class="empty">' + esc(emptyMessage()) + "</div>";
    return;
  }
  $("grid").innerHTML = crafts
    .map(function (craft) {
      const heart = craft.status === "draft"
        ? ""
        : '<button type="button" class="heart' + (craft.favorited ? " on" : "") + '" data-fav="' + craft.id + '" aria-label="Favorite">' +
          (craft.favorited ? "♥" : "♡") + "</button>";
      const badge = craft.status === "draft" ? '<span class="badge">Draft · only you can see this</span>' : "";
      return (
        '<div class="card" tabindex="0" role="link" data-id="' + craft.id + '">' +
        photoHtml(craft, false) +
        '<div class="cb"><div class="ct">' + esc(craft.title) + "</div>" +
        '<div class="loc"><i class="pin"></i>' + esc(craft.location_text || "Location not set") + "</div>" +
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

function fixLeafletIcons() {
  // Leaflet builds the pin address as "folder + file name". A full URL still
  // gets that folder stuck on the front, so the image 404s. Dropping this
  // method makes it use the URL below as it is. The images live on the CDN,
  // next to the Leaflet script, not on this site.
  if (typeof L === "undefined" || L.Icon.Default.prototype._iconsFixed) return;
  delete L.Icon.Default.prototype._getIconUrl;
  L.Icon.Default.mergeOptions({
    iconRetinaUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
    iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
    shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
  });
  L.Icon.Default.prototype._iconsFixed = true;
}

function areaStyle(meters) {
  return {
    radius: meters,
    color: "#c0582b",
    weight: 2,
    fillColor: "#c0582b",
    fillOpacity: 0.15,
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
    formMarker = L.marker(point, { draggable: true }).addTo(formMap);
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
  fixLeafletIcons();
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
  fixLeafletIcons();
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
    if (pin) L.marker(pin).addTo(detailMap);
    detailMap.fitBounds(circle.getBounds(), { padding: [16, 16], maxZoom: 13 });
  } else if (pin) {
    L.marker(pin).addTo(detailMap);
    detailMap.setView(pin, 11);
  } else {
    detailMap.setView(MAP_START, MAP_START_ZOOM);
  }
  setTimeout(function () { if (detailMap) detailMap.invalidateSize(); }, 50);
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
  $("det").innerHTML =
    '<button type="button" class="x" id="closeDet" aria-label="Close">×</button>' +
    '<div class="det">' + photoHtml(craft, true) +
    '<div class="info"><h1>' + esc(craft.title) + "</h1>" +
    '<div class="by">Posted by ' + esc(craft.author_name || (me && me.display_name) || "") + "</div>" +
    draftHint +
    '<div class="kv"><b>Category</b>' + esc(craft.category || "—") + "</div>" +
    '<div class="kv"><b>Tags</b>' + (tags || "—") + "</div>" +
    description +
    '<div class="kv"><b>Dimensions</b>' + esc(craft.dimensions || "—") + "</div>" +
    '<div class="kv"><b>Colors</b>' + esc(craft.colors || "—") + "</div>" +
    '<div class="kv"><b>Tools</b>' + esc(craft.tools || "—") + "</div>" +
    '<div class="para"><b>Backstory</b>' + esc(craft.backstory || "—") + "</div>" +
    note +
    mapBox +
    '<div class="map-caption">' + esc(mapCaption(craft)) + "</div>" +
    mapNote +
    '<div style="margin-top:16px">' + actions + "</div></div></div>";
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
}

async function openDetail(id) {
  const res = await api("GET", "/api/crafts/" + id);
  if (!res.ok) {
    if (!res.loggedOut) toast(errorText(res.data));
    return;
  }
  fillDetail(res.data, false);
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

async function openForm(craft) {
  // Ask again so a name an admin just approved is on the picker.
  await loadMeta();
  document.querySelectorAll("#vForm .f").forEach(function (field) { field.classList.remove("err"); });
  $("formErrors").className = "form-errors hide";
  $("formErrors").textContent = "";
  if (craft) {
    editingId = craft.id;
    selectedCategory = craft.category || "";
    selectedTags = (craft.tags || []).slice();
    setField("iTitle", craft.title);
    setField("iDesc", craft.description);
    setField("iPhoto", craft.image_url);
    setField("iDim", craft.dimensions);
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
  } else {
    editingId = null;
    selectedCategory = "";
    selectedTags = [];
    ["iTitle", "iDesc", "iPhoto", "iDim", "iCol", "iTools", "iBack", "iCustom", "iLoc", "iLat", "iLng"].forEach(function (id) {
      $(id).value = "";
    });
    $("formHeading").textContent = "New Craft Post";
    $("draftNote").textContent = "Not saved yet";
    chooseLocationMode("pin");
    setRadius(10);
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
  renderSelectors();
  show("form");
  setNav(false);
  ensureFormMap();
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
    tags: selectedTags.slice(),
    dimensions: $("iDim").value.trim(),
    colors: $("iCol").value.trim(),
    tools: $("iTools").value.trim(),
    backstory: $("iBack").value.trim(),
    note: $("iCustom").value.trim(),
    location_text: $("iLoc").value.trim(),
    latitude: lat,
    longitude: lng,
    location_mode: mode,
    radius_km: mode === "area" ? radiusKm() : null,
    status: status,
  };
}

function highlight(status, body) {
  const publish = status === "published";
  const checks = [
    ["fTitle", !!body.title],
    ["fDesc", !publish || !!body.description],
    ["fPhotos", !body.image_url || /^https?:\/\//i.test(body.image_url)],
    ["fCat", !publish || !!body.category],
    ["fTags", !publish || body.tags.length > 0],
    ["fDim", !publish || !!body.dimensions],
    ["fCol", !publish || !!body.colors],
    ["fTools", !publish || !!body.tools],
    ["fBack", !publish || !!body.backstory],
    ["fLoc", !publish || !!body.location_text],
  ];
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
    toast(status === "draft" ? "A draft still needs a title." : "Please fix the highlighted fields.");
    return;
  }

  const path = editingId ? "/api/crafts/" + editingId : "/api/crafts";
  const method = editingId ? "PUT" : "POST";
  const res = await api(method, path, body);
  if (!res.ok) {
    if (!res.loggedOut) {
      showFormErrors(errorText(res.data));
      toast("The server rejected the post.");
    }
    return;
  }
  $("formErrors").classList.add("hide");
  if (status === "draft") {
    editingId = res.data.id;
    $("draftNote").textContent = "Saved as draft just now";
    $("formHeading").textContent = "Edit draft";
    // The button is at the bottom. Scroll up so the new heading is visible.
    window.scrollTo(0, 0);
    toast("Draft saved — find it under your name, My drafts.");
    refreshDraftCount();
    return;
  }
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
  fillDetail(
    {
      title: body.title || "Untitled",
      description: body.description,
      image_url: body.image_url,
      category: body.category,
      tags: body.tags,
      dimensions: body.dimensions,
      colors: body.colors,
      tools: body.tools,
      backstory: body.backstory,
      note: body.note,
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
$("mLogout").addEventListener("click", async function () {
  $("menu").classList.remove("open");
  await api("POST", "/api/auth/logout");
  clearSession();
  // Register hides the login form. Logging out should bring that form back.
  setAuthMode(false);
  showLanding();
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

$("saveDraft").addEventListener("click", function () { save("draft"); });
$("publishBtn").addEventListener("click", function () { save("published"); });
$("previewBtn").addEventListener("click", preview);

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
  saveSession(res.data);
  await enterApp();
  toast("Account created. Email verification is skipped in this prototype.");
});

$("showRegister").addEventListener("click", function () {
  const registering = $("registerForm").classList.contains("hide");
  setAuthMode(registering);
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
