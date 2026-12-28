(() => {
  const viewer = document.getElementById("sketch");
  if (!viewer.showModal) return;
  const pages = [...document.querySelectorAll(".drawings a")];
  let current = 0;

  function show(index) {
    current = (index + pages.length) % pages.length;
    const page = pages[current];
    viewer.querySelector(".spread").replaceChildren(page.querySelector("img").cloneNode());
    viewer.querySelector("#caption").textContent = page.textContent.trim();
    viewer.querySelector("#position").textContent = (current + 1) + " / " + pages.length;
  }

  pages.forEach((page, index) => {
    page.setAttribute("aria-haspopup", "dialog");
    page.addEventListener("click", event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      show(index);
      viewer.showModal();
    });
  });
  viewer.addEventListener("keydown", event => {
    if (event.key === "ArrowLeft") show(current - 1);
    if (event.key === "ArrowRight") show(current + 1);
  });
  viewer.querySelector(".icon").addEventListener("click", () => viewer.close());
  for (const control of viewer.querySelectorAll("[data-step]")) {
    control.addEventListener("click", () => show(current + Number(control.dataset.step)));
  }
})();
