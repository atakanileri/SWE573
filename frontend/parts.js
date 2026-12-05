// Extra parts of one craft (issue #27).
// This file is separate from app.js so the size fields and any
// category-specific fields can change without this list.
// The page calls Parts.read(), Parts.fill(list), Parts.clear(), and Parts.html(craft).

var Parts = (function () {
  var rows = [];
  var MAX_PARTS = 12;

  function esc(text) {
    return String(text == null ? "" : text)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function field(card, name) {
    var input = card.querySelector('[data-field="' + name + '"]');
    return input ? input.value : "";
  }

  function collect() {
    var cards = document.querySelectorAll("#partList .part-card");
    if (!cards.length) return;
    rows = [];
    cards.forEach(function (card) {
      rows.push({
        name: field(card, "name"),
        material: field(card, "material"),
        color: field(card, "color"),
        details: field(card, "details"),
      });
    });
  }

  function render() {
    var list = document.getElementById("partList");
    if (!list) return;
    if (!rows.length) {
      list.innerHTML = "";
    } else {
      list.innerHTML = rows.map(function (row, index) {
        return (
          '<div class="part-card">' +
          '<div class="part-head">' +
          '<span class="part-label">Part ' + (index + 1) + "</span>" +
          '<button type="button" class="link" data-remove-part="' + index + '">Remove</button>' +
          "</div>" +
          '<div class="part-grid">' +
          '<label>Name <input data-field="name" maxlength="80" placeholder="Rim" value="' + esc(row.name) + '"></label>' +
          '<label>Material <input data-field="material" maxlength="80" placeholder="clay" value="' + esc(row.material) + '"></label>' +
          '<label>Color <input data-field="color" maxlength="80" placeholder="terracotta" value="' + esc(row.color) + '"></label>' +
          "</div>" +
          '<label class="part-wide">Detail' +
          '<textarea data-field="details" maxlength="400" rows="2" placeholder="A short note about this piece">' +
          esc(row.details) +
          "</textarea></label>" +
          "</div>"
        );
      }).join("");
    }
    var add = document.getElementById("addPart");
    if (add) add.disabled = rows.length >= MAX_PARTS;
  }

  function read() {
    collect();
    var out = [];
    rows.forEach(function (row) {
      var name = row.name.trim();
      var material = row.material.trim();
      var color = row.color.trim();
      var details = row.details.trim();
      if (!name && !material && !color && !details) return;
      out.push({ name: name, material: material, color: color, details: details });
    });
    return out;
  }

  function fill(list) {
    rows = (list || []).map(function (part) {
      return {
        name: part.name || "",
        material: part.material || "",
        color: part.color || "",
        details: part.details || "",
      };
    });
    render();
  }

  function clear() {
    rows = [];
    render();
  }

  function html(craft) {
    var parts = (craft && craft.parts) || [];
    if (!parts.length) return "";
    var items = parts.map(function (part) {
      var bits = [];
      if (part.material) bits.push(esc(part.material));
      if (part.color) bits.push(esc(part.color));
      var meta = bits.length ? '<span class="part-meta">' + bits.join(" · ") + "</span>" : "";
      var note = part.details ? '<span class="part-note">' + esc(part.details) + "</span>" : "";
      return '<li><span class="part-name">' + esc(part.name) + "</span>" + meta + note + "</li>";
    }).join("");
    return '<div class="parts"><div class="kv"><b>Parts</b></div><ul class="part-show">' + items + "</ul></div>";
  }

  var list = document.getElementById("partList");
  if (list) {
    list.addEventListener("click", function (event) {
      var button = event.target.closest("[data-remove-part]");
      if (!button) return;
      collect();
      var index = Number(button.getAttribute("data-remove-part"));
      rows.splice(index, 1);
      render();
    });
  }
  var add = document.getElementById("addPart");
  if (add) {
    add.addEventListener("click", function () {
      collect();
      if (rows.length >= MAX_PARTS) return;
      rows.push({ name: "", material: "", color: "", details: "" });
      render();
    });
  }

  return { read: read, fill: fill, clear: clear, html: html };
})();
