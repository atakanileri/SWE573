// Color picker for the Colors field (FR-31).
// The text box is what gets saved. The wheel only adds to that box.
// A picked color is written as "name #hex", so a search for the name
// still matches, and the post page can paint a swatch from the hex.
// Old posts are plain words in the same box. Those words still show,
// and a word in the list below also gets a swatch.
// The page calls Colors.refresh() when the form opens, and Colors.html(text)
// when it draws a post.

var Colors = (function () {
  // Name, then hex. The picker stores the closest name. The same list
  // is how a typed word such as "indigo" or "Madder red" gets a swatch.
  // "gray" is only so an old post that says gray still matches; the
  // picker stores "grey", because that row comes first for this hex.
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

  function esc(text) {
    return String(text == null ? "" : text)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  // The box is "red, indigo". Split on commas and drop blanks.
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

  function rgb(hex) {
    return [
      parseInt(hex.slice(1, 3), 16),
      parseInt(hex.slice(3, 5), 16),
      parseInt(hex.slice(5, 7), 16)
    ];
  }

  // Squared distance is enough: we only need which name is closer.
  // On a tie the earlier name in NAMED wins.
  function nearestName(hex) {
    var picked = rgb(hex);
    var bestName = NAMED[0][0];
    var bestDist = Infinity;
    for (var n = 0; n < NAMED.length; n++) {
      var sample = rgb(NAMED[n][1]);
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

  // Hex on the token wins, so the swatch is the color that was picked.
  // A plain word uses the list. An unknown word has no swatch.
  function swatchFor(token) {
    var hex = hexIn(token);
    if (hex) return hex;
    return BY_NAME[token.trim().toLowerCase()] || "";
  }

  function swatchHtml(hex) {
    if (!hex) return "";
    return '<span class="color-swatch" style="background:' + hex + '"></span>';
  }

  function html(value) {
    var list = tokens(value);
    if (!list.length) return "—";
    return list.map(function (token) {
      return '<span class="color-token">' + swatchHtml(swatchFor(token)) + esc(token) + "</span>";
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

  function addPicked(raw) {
    var hex = String(raw || "").trim().toLowerCase();
    if (!/^#[0-9a-f]{6}$/.test(hex)) return;
    var input = document.getElementById("iCol");
    if (!input) return;
    var list = tokens(input.value);
    for (var n = 0; n < list.length; n++) {
      if (hexIn(list[n]) === hex) {
        render();
        return;
      }
    }
    var name = nearestName(hex);
    var label = name + " " + hex;
    var added = false;
    for (var m = 0; m < list.length; m++) {
      // The same word typed by hand gets the hex filled in, instead of a second chip.
      if (!hexIn(list[m]) && list[m].toLowerCase() === name) {
        list[m] = label;
        added = true;
      }
    }
    if (!added) list.push(label);
    write(list);
  }

  function removeAt(index) {
    var input = document.getElementById("iCol");
    if (!input) return;
    var list = tokens(input.value);
    if (index < 0 || index >= list.length) return;
    list.splice(index, 1);
    write(list);
  }

  function bind() {
    var input = document.getElementById("iCol");
    var pick = document.getElementById("iColorPick");
    var add = document.getElementById("addColor");
    var chips = document.getElementById("colorChips");
    if (input) input.addEventListener("input", render);
    if (add && pick) {
      add.addEventListener("click", function () { addPicked(pick.value); });
    }
    // Closing the wheel fires change. Add color uses whatever the wheel shows.
    if (pick) pick.addEventListener("change", function () { addPicked(pick.value); });
    if (chips) {
      chips.addEventListener("click", function (event) {
        var button = event.target.closest("[data-color-index]");
        if (!button) return;
        removeAt(Number(button.getAttribute("data-color-index")));
      });
    }
  }

  bind();

  return {
    refresh: render,
    html: html
  };
})();
