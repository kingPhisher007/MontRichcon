(function () {
  var b = document.getElementById("print-now");
  if (b) b.addEventListener("click", function () { window.print(); });
  if (document.body.dataset.autoprint) setTimeout(function () { window.print(); }, 300);
})();
