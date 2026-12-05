// Category-specific fields (issue #29, ADR 016).
//
// This file is separate from app.js on purpose. The size section and a
// later "parts of a craft" change also edit the form. The lists live on
// the server (GET /api/category-fields). This file only draws them.

var categoryFieldCatalog = null;
// Answers typed for a category during this visit to the form, so switching
// away and back does not wipe the boxes.
var categoryFieldDrafts = {};
// Answers loaded with the post, used if the dropdowns have not been drawn.
var unpaintedCategoryFields = null;

async function loadCategoryFieldCatalog() {
  if (categoryFieldCatalog) return;
  const res = await api("GET", "/api/category-fields");
  if (res.ok && res.data) categoryFieldCatalog = res.data;
}

function seedCategoryFields(craft) {
  categoryFieldDrafts = {};
  unpaintedCategoryFields = null;
  const box = $("categoryFields");
  if (box) {
    box.removeAttribute("data-category");
    box.innerHTML = "";
    box.classList.add("hide");
  }
  if (!craft || !craft.category) return;
  const saved = {};
  (craft.category_fields || []).forEach(function (row) {
    if (row && row.key && row.value) saved[row.key] = row.value;
  });
  categoryFieldDrafts[craft.category] = saved;
  unpaintedCategoryFields = { category: craft.category, fields: saved };
}

function readFieldsFromDom() {
  const out = {};
  const box = $("categoryFields");
  if (!box) return out;
  const selects = box.querySelectorAll("select[data-field]");
  for (let i = 0; i < selects.length; i++) {
    const select = selects[i];
    const key = select.getAttribute("data-field");
    if (!key) continue;
    if (select.value === "__other__") {
      const input = $("cf-" + key + "-other");
      const text = input ? input.value.trim() : "";
      if (text) out[key] = text;
    } else if (select.value) {
      out[key] = select.value;
    }
  }
  return out;
}

function readCategoryFields() {
  const box = $("categoryFields");
  if (box && box.getAttribute("data-category") === selectedCategory) {
    return readFieldsFromDom();
  }
  if (unpaintedCategoryFields && unpaintedCategoryFields.category === selectedCategory) {
    return unpaintedCategoryFields.fields;
  }
  return {};
}

function stashVisibleFields() {
  const box = $("categoryFields");
  if (!box) return;
  const marked = box.getAttribute("data-category");
  if (!marked) return;
  categoryFieldDrafts[marked] = readFieldsFromDom();
}

function fieldControl(field, saved) {
  const known = field.options.filter(function (option) { return option !== "Other"; });
  const isOther = !!saved && known.indexOf(saved) < 0;
  const options = ['<option value="">—</option>'];
  known.forEach(function (option) {
    const selected = option === saved ? " selected" : "";
    options.push('<option value="' + esc(option) + '"' + selected + ">" + esc(option) + "</option>");
  });
  options.push('<option value="__other__"' + (isOther ? " selected" : "") + ">Other</option>");
  const otherClass = isOther ? "cat-other" : "cat-other hide";
  return (
    '<div class="f cat-field">' +
    '<label for="cf-' + field.key + '">' + esc(field.label) +
    ' <span class="opt">(optional)</span></label>' +
    '<select id="cf-' + field.key + '" data-field="' + field.key + '">' +
    options.join("") + "</select>" +
    '<label class="sr" for="cf-' + field.key + '-other">Other ' + esc(field.label) + "</label>" +
    '<input id="cf-' + field.key + '-other" class="' + otherClass + '" maxlength="80" ' +
    'placeholder="Type a short answer" value="' + esc(isOther ? saved : "") + '">' +
    "</div>"
  );
}

function paintCategoryFields() {
  const box = $("categoryFields");
  if (!box || !categoryFieldCatalog) return;
  stashVisibleFields();
  const spec = categoryFieldCatalog[selectedCategory];
  if (!spec || !spec.length) {
    box.innerHTML = "";
    box.classList.add("hide");
    box.removeAttribute("data-category");
    return;
  }
  const saved = categoryFieldDrafts[selectedCategory] || {};
  const controls = spec.map(function (field) {
    return fieldControl(field, saved[field.key] || "");
  }).join("");
  box.classList.remove("hide");
  box.setAttribute("data-category", selectedCategory);
  unpaintedCategoryFields = null;
  box.innerHTML =
    "<h2>" + esc(selectedCategory) + " details</h2>" +
    '<p class="hint">Optional. These do not block publishing. Choose Other to type a short answer.</p>' +
    '<div class="row">' + controls + "</div>";
}

function categoryFieldLines(craft) {
  const rows = craft.category_fields || [];
  if (!rows.length) return "";
  return rows.map(function (row) {
    return '<div class="kv"><b>' + esc(row.label) + "</b>" + esc(row.value) + "</div>";
  }).join("");
}

function categoryFieldsForPreview(category, values) {
  const spec = (categoryFieldCatalog && categoryFieldCatalog[category]) || [];
  const lines = [];
  spec.forEach(function (field) {
    const value = values && values[field.key];
    if (value) lines.push({ key: field.key, label: field.label, value: value });
  });
  return lines;
}

document.addEventListener("change", function (event) {
  const select = event.target;
  if (!select || !select.matches || !select.matches("#categoryFields select[data-field]")) return;
  const key = select.getAttribute("data-field");
  const input = $("cf-" + key + "-other");
  if (!input) return;
  const show = select.value === "__other__";
  input.classList.toggle("hide", !show);
  if (show) input.focus();
});

// renderSelectors is defined in app.js, which is loaded first. Drawing the
// chips also refreshes this block, so a category click updates the fields.
var paintSelectors = renderSelectors;
renderSelectors = function () {
  paintSelectors();
  paintCategoryFields();
};
