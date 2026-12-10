/* Theme toggle and mobile menu. No libraries. The theme choice is remembered in this browser only. */
(function () {
  var root = document.documentElement;
  function current() {
    return root.getAttribute("data-theme") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  }
  function sync() {
    document.querySelectorAll("[data-theme-toggle]").forEach(function (b) {
      var dark = current() === "dark";
      b.setAttribute("aria-pressed", dark ? "true" : "false");
      b.setAttribute("aria-label", dark ? "Switch to light mode" : "Switch to dark mode");
      b.querySelectorAll("[data-for]").forEach(function (el) { el.hidden = el.getAttribute("data-for") !== (dark ? "dark" : "light"); });
    });
  }
  document.addEventListener("click", function (e) {
    var t = e.target.closest("[data-theme-toggle]");
    if (t) {
      var next = current() === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("theme", next); } catch (err) {}
      sync();
    }
    var m = e.target.closest("[data-menu]");
    if (m) {
      var rail = document.getElementById("rail");
      var open = rail.classList.toggle("open");
      m.setAttribute("aria-expanded", open ? "true" : "false");
    }
  });
  /* Live total on the purchase form: quantity x price. The server works it out again when you save. */
  var q = document.getElementById("id_quantity"), pr = document.getElementById("id_unit_price"), out = document.getElementById("total-preview");
  if (q && pr && out) {
    var calc = function () {
      var t = parseFloat(q.value) * parseFloat(pr.value);
      out.textContent = isFinite(t) ? t.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : "-";
    };
    q.addEventListener("input", calc); pr.addEventListener("input", calc); calc();
  }
  /* Order form: fill the price when a block is chosen, and keep a running total. The server works it out again on save. */
  var of = document.getElementById("order-form"), ot = document.getElementById("order-total");
  if (of && ot) {
    var prices = {};
    try { prices = JSON.parse(of.getAttribute("data-prices") || "{}"); } catch (err) {}
    var rows = of.querySelectorAll(".line-row");
    var total = function () {
      var sum = 0;
      rows.forEach(function (r) {
        var q = parseFloat(r.querySelector("[name$='-quantity']").value), p = parseFloat(r.querySelector("[name$='-unit_price']").value);
        if (isFinite(q) && isFinite(p)) sum += q * p;
      });
      ot.textContent = sum ? sum.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : "-";
    };
    rows.forEach(function (r) {
      var sel = r.querySelector("[name$='-product']"), pr = r.querySelector("[name$='-unit_price']"), q = r.querySelector("[name$='-quantity']");
      sel.addEventListener("change", function () { if (prices[sel.value] !== undefined && (!pr.value || pr.readOnly)) pr.value = prices[sel.value]; total(); });
      q.addEventListener("input", total); pr.addEventListener("input", total);
    });
    total();
  }
  sync();
})();

// Sprint 6: any button with data-print opens the browser's print dialog (which can also save as PDF).
document.addEventListener("click", function (e) {
  var b = e.target.closest("[data-print]");
  if (b) { e.preventDefault(); window.print(); }
});
