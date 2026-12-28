(() => {
  const nav = document.getElementById("navigation");
  const menu = document.getElementById("menu");
  const find = document.getElementById("find");
  const search = document.getElementById("search");
  const query = document.getElementById("query");
  const results = document.getElementById("results");
  const narrow = matchMedia("(max-width:60rem)");

  function collapse(root) {
    for (const item of root.querySelectorAll("details[open]")) item.open = false;
  }

  function showMenu(open) {
    if (!open) collapse(nav);
    menu.hidden = !narrow.matches;
    menu.setAttribute("aria-expanded", String(open));
    menu.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    nav.classList.toggle("compact", narrow.matches);
    nav.hidden = narrow.matches && !open;
  }

  document.body.classList.add("enhanced");
  showMenu(false);
  narrow.addEventListener("change", () => showMenu(false));
  menu.addEventListener("click", () => showMenu(nav.hidden));
  nav.addEventListener("click", event => {
    const summary = event.target.closest("summary");
    if (summary) {
      const current = summary.parentElement;
      for (const other of current.parentElement.querySelectorAll(":scope > details")) {
        if (other !== current || current.open) {
          collapse(other);
          if (other !== current) other.open = false;
        }
      }
    }
    if (event.target.closest("a")) showMenu(false);
  });

  function dismiss(event) {
    if (!nav.contains(event.target) && !menu.contains(event.target) && !search.open) {
      showMenu(false);
    }
  }
  // Keep the page stationary between a pointer press and its click.
  document.addEventListener("click", dismiss);
  document.addEventListener("focusin", event => {
    if (!narrow.matches || event.target.matches(":focus-visible")) dismiss(event);
  });
  document.addEventListener("keydown", event => {
    if (event.key !== "Escape" || search.open) return;
    const open = [...nav.querySelectorAll("details[open]")].pop();
    if (open) {
      open.open = false;
      open.querySelector("summary").focus();
    } else if (narrow.matches && !nav.hidden) {
      showMenu(false);
      menu.focus();
    }
  });

  const normalize = value => value.toLowerCase().normalize("NFKD")
    .replace(/[’']/g, "").replace(/[^a-z0-9]+/g, " ").trim();
  const links = new Map();
  for (const link of document.querySelectorAll("main a, nav a:not(.start), #article-index a")) {
    if (nav.contains(link) && link.href === location.origin + location.pathname) {
      link.setAttribute("aria-current", "page");
    }
    const group = link.closest("details")?.querySelector("summary")?.textContent || "";
    const alt = link.querySelector("img")?.alt || link.querySelector('[role="img"]')?.getAttribute("aria-label");
    const row = link.closest("#library li");
    if (row && !link.matches(".actions a[aria-label]")) continue;
    const title = (row || link).querySelector(".paper-title")?.textContent;
    const label = title || alt || link.textContent.trim().replace(/,$/, "");
    const citation = row?.querySelector(".citation") || link.closest(".citation");
    const keywords = [label, group, citation?.textContent, row?.dataset.words, link.href,
      link.textContent, link.dataset.keywords, links.get(link.href)?.words];
    links.set(link.href, {label, words:normalize(keywords.join(" "))});
  }
  function filter() {
    const terms = normalize(query.value).split(" ");
    results.replaceChildren();
    for (const [href, entry] of links) {
      if (!terms.every(term => entry.words.includes(term))) continue;
      const item = document.createElement("li");
      const link = document.createElement("a");
      link.href = href;
      link.textContent = entry.label;
      item.append(link);
      results.append(item);
    }
    results.scrollTop = 0;
    const count = results.childElementCount;
    search.querySelector("p").textContent = count
      ? count + (count === 1 ? " result" : " results")
      : "No results. Try a topic, a name or a filename.";
  }
  find.hidden = false;
  find.addEventListener("click", () => {
    collapse(nav);
    query.value = "";
    filter();
    search.showModal();
  });
  query.addEventListener("input", filter);
  query.addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.isComposing) results.querySelector("a")?.click();
  });
  search.addEventListener("click", event => {
    if (event.target.closest("a")) search.close();
    if (event.target !== search) return;
    const box = search.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right ||
        event.clientY < box.top || event.clientY > box.bottom) search.close();
  });
})();
