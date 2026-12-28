(() => {
  const library = document.querySelector("#library");
  const form = library.querySelector("form");
  const status = library.querySelector("[role=status]");
  const download = library.querySelector("#export");
  const groups = [...library.querySelectorAll("section")].map(section => ({
    section, list:section.querySelector("ol"), rows:[...section.querySelectorAll("li")]
  }));
  const normalize = s => s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  const visible = () => [...library.querySelectorAll("li:not([hidden])")];
  const bib = row => row.querySelector("pre").textContent;

  function apply() {
    const params = new URLSearchParams(location.search);
    for (const field of form.elements) {
      if (!field.name) continue;
      field.value = params.get(field.name) || "";
      if (field.selectedIndex === -1) field.selectedIndex = 0;
    }
    const {type, year, q, sort} = Object.fromEntries(new FormData(form));
    const terms = normalize(q).trim().split(/\s+/);
    for (const {section, list, rows} of groups) {
      const order = sort === "oldest" ? [...rows].reverse() : rows;
      if (list.firstElementChild !== order[0]) list.replaceChildren(...order);
      let count = 0;
      for (const row of rows) {
        const words = normalize([row.id, row.dataset.words, row.querySelector(".citation").textContent].join(" "));
        row.hidden = Boolean((type && type !== section.dataset.type) ||
          (year && year !== row.dataset.year) || !terms.every(term => words.includes(term)));
        if (!row.hidden) count++;
      }
      section.querySelector("h2 span").textContent = count;
      section.hidden = !count;
    }
    const total = visible().length;
    status.textContent = total ? total + (total === 1 ? " result" : " results") : "No results";
    download.disabled = !total;
  }

  function update(reset = false) {
    const url = new URL(location.href);
    url.hash = "";
    for (const [key, value] of new FormData(form)) {
      if (reset || !value || (key === "sort" && value === "newest")) url.searchParams.delete(key);
      else url.searchParams.set(key, value);
    }
    if (url.href !== location.href) history.pushState(null, "", url);
    apply();
  }

  function save(rows, filename) {
    const data = rows.map(bib).join("\n\n") + "\n";
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([data], {type:"application/x-bibtex"}));
    link.download = filename + ".bib";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  }

  form.addEventListener("input", () => update());
  form.addEventListener("submit", e => e.preventDefault());
  form.addEventListener("reset", e => {e.preventDefault(); update(true)});
  window.addEventListener("popstate", apply);
  download.addEventListener("click", () => save(visible(), "publications"));
  library.addEventListener("click", async event => {
    const action = event.target.dataset.action;
    if (!action) return;
    const row = event.target.closest("li");
    if (action === "download") return save([row], row.id);
    const source = row.querySelector(action === "bib" ? "pre" : ".citation");
    try {
      await navigator.clipboard.writeText(source.textContent);
      event.target.textContent = "Copied";
    } catch {
      window.getSelection().selectAllChildren(source);
      event.target.textContent = "Selected — copy manually";
    }
    setTimeout(() => {
      event.target.textContent = action === "bib" ? "Copy" : "Copy citation";
    }, 2000);
  });
  apply();
  form.hidden = download.hidden = false;
  for (const button of library.querySelectorAll("[data-action]")) button.hidden = false;
})();
