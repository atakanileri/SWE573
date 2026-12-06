// Color picker for the Colors field (FR-31).
// The text box is what gets saved. The wheel only proposes a color.
// A color is written into the box when Add is pressed, as "name #hex",
// so a search for the name still matches and the post can paint a swatch.
// Dragging the wheel never writes the box. Old posts are plain words in
// the same box. A word in the list below also gets a swatch.
// The page calls Colors.refresh() when the form opens, and Colors.html(text)
// when it draws a post.

var Colors = (function () {
  // Name, then hex. Add stores the closest name. The same list is how a
  // typed word such as "indigo" or "Madder red" gets a swatch.
  // "gray" is only so an old post that says gray still matches. Add stores
  // "grey", because that row comes first for this hex.
  var NAMED = [
    ["red", "#e53935"],
    ["madder red", "#a32020"],
    ["coral red", "#e06a5c"],
    ["pink", "#ec407a"],
    ["orange", "#fb8c00"],
    ["ochre", "#cc7722"],
    ["gold", "#c9a227"],
    ["yellow", "#fdd835"],
    ["cream", "#f3e6d0"],
    ["natural", "#e7d7c1"],
    ["green", "#43a047"],
    ["sage", "#7a8f6a"],
    ["teal", "#00897b"],
    ["turquoise", "#1abc9c"],
    ["blue", "#1e88e5"],
    ["cobalt blue", "#1a4f9c"],
    ["indigo", "#3949ab"],
    ["purple", "#8e24aa"],
    ["brown", "#6d4c41"],
    ["walnut", "#6b4a32"],
    ["clay", "#c2755a"],
    ["black", "#212121"],
    ["grey", "#9e9e9e"],
    ["gray", "#9e9e9e"],
    ["white", "#f7f7f7"],
    ["silver", "#c0c0c0"]
  ];

  var BY_NAME = {};
  for (var i = 0; i < NAMED.length; i++) {
    BY_NAME[NAMED[i][0]] = NAMED[i][1];
  }

  var MAX_LENGTH = 200;
  // The wheel is a disc. Angle is the hue. Distance from the center is
  // the saturation. The slider is the lightness (value in HSV).
  var SIZE = 168;
  var RADIUS = 76;
  var hue = 16;
  var sat = 0.54;
  var val = 0.76;
  var dragging = false;
  // Painted once per lightness. Dragging only copies it and moves the ring.
  var disc = document.createElement("canvas");
  disc.width = SIZE;
  disc.height = SIZE;

  function esc(text) {
    return String(text == null ? "" : text)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function tokens(value) {
    return String(value || "")
      .split(",")
      .map(function (part) { return part.trim(); })
      .filter(Boolean);
  }

  // A real hex is # and six digits. Anything else is not used as a color,
  // so a typed word cannot change the page's CSS.
  function hexIn(token) {
    var match = String(token).match(/#([0-9a-fA-F]{6})(?![0-9a-fA-F])/);
    if (!match) return "";
    return "#" + match[1].toLowerCase();
  }

  function rgbOf(hex) {
    return [
      parseInt(hex.slice(1, 3), 16),
      parseInt(hex.slice(3, 5), 16),
      parseInt(hex.slice(5, 7), 16)
    ];
  }

  function hexByte(n) {
    if (n < 0) n = 0;
    if (n > 255) n = 255;
    var s = n.toString(16);
    return s.length === 1 ? "0" + s : s;
  }

  // h is 0–360, s and v are 0–1. This is the usual HSV conversion.
  function hsvToRgb(h, s, v) {
    h = ((h % 360) + 360) % 360;
    var c = v * s;
    var x = c * (1 - Math.abs((h / 60) % 2 - 1));
    var m = v - c;
    var r = 0;
    var g = 0;
    var b = 0;
    if (h < 60) { r = c; g = x; }
    else if (h < 120) { r = x; g = c; }
    else if (h < 180) { g = c; b = x; }
    else if (h < 240) { g = x; b = c; }
    else if (h < 300) { r = x; b = c; }
    else { r = c; b = x; }
    return [
      Math.round((r + m) * 255),
      Math.round((g + m) * 255),
      Math.round((b + m) * 255)
    ];
  }

  function rgbToHex(rgb) {
    return "#" + hexByte(rgb[0]) + hexByte(rgb[1]) + hexByte(rgb[2]);
  }

  // Squared distance is enough: we only need which name is closer.
  // On a tie the earlier name in NAMED wins.
  function nearestName(hex) {
    var picked = rgbOf(hex);
    var bestName = NAMED[0][0];
    var bestDist = Infinity;
    for (var n = 0; n < NAMED.length; n++) {
      var sample = rgbOf(NAMED[n][1]);
      var dist =
        (picked[0] - sample[0]) * (picked[0] - sample[0]) +
        (picked[1] - sample[1]) * (picked[1] - sample[1]) +
        (picked[2] - sample[2]) * (picked[2] - sample[2]);
      if (dist < bestDist) {
        bestDist = dist;
        bestName = NAMED[n][0];
      }
    }
    return bestName;
  }

  function swatchFor(token) {
    var hex = hexIn(token);
    if (hex) return hex;
    return BY_NAME[token.trim().toLowerCase()] || "";
  }

  function swatchHtml(hex) {
    if (!hex) return "";
    // No title. Readers must not see the hex, including as a tooltip.
    return '<span class="color-swatch" style="background:' + hex + '"></span>';
  }

  // The post shows the name. The hex stays in the saved text for search.
  // A token that is only "#c2755a" uses the nearest name.
  function readerLabel(token) {
    var hex = hexIn(token);
    if (!hex) return token.trim();
    var name = token.replace(/#[0-9a-fA-F]{6}(?![0-9a-fA-F])/g, "").replace(/\s+/g, " ").trim();
    if (!name) return nearestName(hex);
    return name;
  }

  function html(value) {
    var list = tokens(value);
    if (!list.length) return "—";
    return list.map(function (token) {
      return '<span class="color-token">' + swatchHtml(swatchFor(token)) + esc(readerLabel(token)) + "</span>";
    }).join("");
  }

  function render() {
    var box = document.getElementById("colorChips");
    var input = document.getElementById("iCol");
    if (!box || !input) return;
    var list = tokens(input.value);
    if (!list.length) {
      box.innerHTML = "";
      return;
    }
    box.innerHTML = list.map(function (token, index) {
      return (
        '<span class="color-chip">' +
        swatchHtml(swatchFor(token)) +
        "<span>" + esc(token) + "</span>" +
        '<button type="button" class="color-x" data-color-index="' + index + '" aria-label="Remove ' + esc(token) + '">×</button>' +
        "</span>"
      );
    }).join("");
  }

  function write(list) {
    var input = document.getElementById("iCol");
    if (!input) return false;
    var next = list.join(", ");
    if (next.length > MAX_LENGTH) {
      if (typeof toast === "function") toast("Colors can be at most 200 characters.");
      return false;
    }
    input.value = next;
    render();
    return true;
  }

  function removeAt(index) {
    var input = document.getElementById("iCol");
    if (!input) return;
    var list = tokens(input.value);
    if (index < 0 || index >= list.length) return;
    list.splice(index, 1);
    write(list);
  }

  function currentHex() {
    return rgbToHex(hsvToRgb(hue, sat, val));
  }

  function drawDisc() {
    var ctx = disc.getContext("2d");
    var img = ctx.createImageData(SIZE, SIZE);
    var data = img.data;
    var cx = SIZE / 2;
    var cy = SIZE / 2;
    for (var y = 0; y < SIZE; y++) {
      for (var x = 0; x < SIZE; x++) {
        var dx = x - cx;
        var dy = y - cy;
        var dist = Math.sqrt(dx * dx + dy * dy);
        var i = (y * SIZE + x) * 4;
        if (dist > RADIUS) continue;
        var angle = (Math.atan2(dy, dx) * 180 / Math.PI + 360) % 360;
        var rgb = hsvToRgb(angle, dist / RADIUS, val);
        data[i] = rgb[0];
        data[i + 1] = rgb[1];
        data[i + 2] = rgb[2];
        data[i + 3] = 255;
      }
    }
    ctx.putImageData(img, 0, 0);
  }

  // Copies the disc and draws the ring. Does not touch the text box.
  function paint() {
    var canvas = document.getElementById("colorWheel");
    if (!canvas) return;
    var ctx = canvas.getContext("2d");
    var cx = SIZE / 2;
    var cy = SIZE / 2;
    ctx.clearRect(0, 0, SIZE, SIZE);
    ctx.drawImage(disc, 0, 0);
    ctx.beginPath();
    ctx.arc(cx, cy, RADIUS + 0.5, 0, Math.PI * 2);
    ctx.strokeStyle = "#d8cdbb";
    ctx.lineWidth = 1;
    ctx.stroke();
    var rad = hue * Math.PI / 180;
    var mx = cx + Math.cos(rad) * sat * RADIUS;
    var my = cy + Math.sin(rad) * sat * RADIUS;
    ctx.beginPath();
    ctx.arc(mx, my, 6, 0, Math.PI * 2);
    ctx.strokeStyle = "#fffcf7";
    ctx.lineWidth = 3;
    ctx.stroke();
    ctx.strokeStyle = "#3a3128";
    ctx.lineWidth = 1;
    ctx.stroke();
    var hex = currentHex();
    var preview = document.getElementById("colorPreview");
    var readout = document.getElementById("colorReadout");
    if (preview) preview.style.background = hex;
    if (readout) readout.textContent = nearestName(hex) + " " + hex;
  }

  function showPicker() {
    drawDisc();
    paint();
  }

  function setFromPoint(x, y) {
    var dx = x - SIZE / 2;
    var dy = y - SIZE / 2;
    var dist = Math.sqrt(dx * dx + dy * dy);
    if (dist > RADIUS) dist = RADIUS;
    sat = dist / RADIUS;
    hue = (Math.atan2(dy, dx) * 180 / Math.PI + 360) % 360;
    paint();
  }

  function pointOnWheel(event) {
    var canvas = document.getElementById("colorWheel");
    var rect = canvas.getBoundingClientRect();
    return {
      x: (event.clientX - rect.left) * (canvas.width / rect.width),
      y: (event.clientY - rect.top) * (canvas.height / rect.height)
    };
  }

  function alreadyListed(hex, label) {
    var input = document.getElementById("iCol");
    if (!input) return false;
    var wanted = label.toLowerCase();
    var list = tokens(input.value);
    for (var n = 0; n < list.length; n++) {
      if (hexIn(list[n]) === hex) return true;
      if (list[n].toLowerCase() === wanted) return true;
    }
    return false;
  }

  // The only place a picked color is written. Called from the Add button.
  function addCurrent() {
    var input = document.getElementById("iCol");
    if (!input) return false;
    var hex = currentHex();
    var label = nearestName(hex) + " " + hex;
    if (alreadyListed(hex, label)) {
      if (typeof toast === "function") toast("That color is already in the list.");
      return false;
    }
    var list = tokens(input.value);
    list.push(label);
    return write(list);
  }

  function popup() {
    return document.getElementById("colorPop");
  }

  function openPop() {
    var pop = popup();
    if (!pop) return;
    var slider = document.getElementById("colorValue");
    if (slider) val = Number(slider.value) / 100;
    pop.classList.remove("hide");
    showPicker();
  }

  function closePop() {
    var pop = popup();
    if (pop) pop.classList.add("hide");
  }

  function bind() {
    var input = document.getElementById("iCol");
    var open = document.getElementById("openColor");
    var chips = document.getElementById("colorChips");
    var wheel = document.getElementById("colorWheel");
    var slider = document.getElementById("colorValue");
    var add = document.getElementById("confirmColor");
    var cancel = document.getElementById("cancelColor");

    if (input) input.addEventListener("input", render);
    if (open) open.addEventListener("click", openPop);
    if (cancel) cancel.addEventListener("click", closePop);
    if (add) {
      add.addEventListener("click", function () {
        if (addCurrent()) closePop();
      });
    }
    if (slider) {
      slider.addEventListener("input", function () {
        val = Number(slider.value) / 100;
        showPicker();
      });
    }
    if (wheel) {
      wheel.addEventListener("pointerdown", function (event) {
        dragging = true;
        wheel.setPointerCapture(event.pointerId);
        var pt = pointOnWheel(event);
        setFromPoint(pt.x, pt.y);
      });
      wheel.addEventListener("pointermove", function (event) {
        if (!dragging) return;
        var pt = pointOnWheel(event);
        setFromPoint(pt.x, pt.y);
      });
      wheel.addEventListener("pointerup", function () { dragging = false; });
      wheel.addEventListener("pointercancel", function () { dragging = false; });
    }
    if (chips) {
      chips.addEventListener("click", function (event) {
        var button = event.target.closest("[data-color-index]");
        if (!button) return;
        removeAt(Number(button.getAttribute("data-color-index")));
      });
    }
    document.addEventListener("keydown", function (event) {
      if (event.key !== "Escape") return;
      var pop = popup();
      if (!pop || pop.classList.contains("hide")) return;
      closePop();
    });
    document.addEventListener("pointerdown", function (event) {
      var pop = popup();
      if (!pop || pop.classList.contains("hide")) return;
      if (event.target.closest("#colorPop") || event.target.closest("#openColor")) return;
      closePop();
    });
  }

  bind();

  return {
    refresh: function () {
      closePop();
      render();
    },
    html: html
  };
})();
