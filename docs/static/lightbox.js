// Click a figure to view it enlarged; click anywhere or press Esc to close.
// Without JavaScript the links still open the full image.
(function () {
  var box = null;

  function close() {
    if (box) { box.remove(); box = null; }
  }

  document.addEventListener("click", function (e) {
    var link = e.target.closest && e.target.closest("a.zoom");
    if (!link) return;
    if (e.metaKey || e.ctrlKey || e.shiftKey) return; // let people open in a new tab
    e.preventDefault();
    close();
    box = document.createElement("div");
    box.className = "lightbox";
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-label", "Enlarged figure");
    var img = document.createElement("img");
    img.src = link.getAttribute("href");
    var inner = link.querySelector("img");
    img.alt = inner ? inner.alt : "";
    box.appendChild(img);
    box.addEventListener("click", close);
    document.body.appendChild(box);
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") close();
  });
})();
