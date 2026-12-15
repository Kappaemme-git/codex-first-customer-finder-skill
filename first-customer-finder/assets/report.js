// All controls operate on the embedded report. Keep original ranks for feedback.
const cards = Array.from(document.querySelectorAll(".prospect"));
const toolbar = document.querySelector("#filters");
const links = Array.from(document.querySelectorAll(".mast nav a"));
const entries = Array.from(document.querySelectorAll(".entry"));
function highlight(items, active) {
  items.forEach(item => {
    if (item === active) item.setAttribute("aria-current", "location");
    else item.removeAttribute("aria-current");
  });
}
function updateLocation() {
  const section = links.filter(link => document.querySelector(link.hash).getBoundingClientRect().top <= 90).pop();
  highlight(links, section || links[0]);
  const shown = cards.filter(card => !card.hidden);
  const current = shown.filter(card => card.getBoundingClientRect().top <= 125).pop() || shown[0];
  const entry = entries[cards.indexOf(current)];
  if (entry && !entry.hasAttribute("aria-current") && window.innerWidth > 800) {
    const list = entry.parentNode;
    const top = entry.getBoundingClientRect().top - list.getBoundingClientRect().top;
    if (top < 0 || top + entry.offsetHeight > list.clientHeight) list.scrollTop += top;
  }
  highlight(entries, entry);
}
window.addEventListener("scroll", updateLocation, {passive:true});
updateLocation();

let openedForPrint = [];
window.addEventListener("beforeprint", () => {
  openedForPrint = Array.from(document.querySelectorAll("details:not([open])"));
  for (const section of openedForPrint) section.open = true;
});
window.addEventListener("afterprint", () => {
  for (const section of openedForPrint) section.open = false;
});

if (cards.length) {
  const search = toolbar.querySelector("input");
  const stage = toolbar.querySelector("#stage");
  const route = toolbar.querySelector("#route");
  const count = toolbar.querySelector("output");
  const index = cards.map(card => card.textContent.toLowerCase());

  for (const value of new Set(cards.map(card => card.dataset.stage))) {
    if (value !== "None") stage.add(new Option(value, value));
  }
  function filter() {
    // When filtering from a sticky sidebar, show the first result next to the controls.
    const workspace = toolbar.closest(".workspace");
    const returnToStart = workspace.getBoundingClientRect().top < 0 && window.innerWidth > 800;
    const terms = search.value.toLowerCase().trim().split(/\s+/);
    let visible = 0;
    cards.forEach((card, i) => {
      card.hidden = Boolean((stage.value && stage.value !== card.dataset.stage) ||
                    (route.value && route.value !== card.dataset.route) ||
                    !terms.every(term => index[i].includes(term)));
      entries[i].hidden = card.hidden;
      if (!card.hidden) visible++;
    });
    count.textContent = visible + " of " + cards.length + " shown";
    document.querySelector(".empty").hidden = visible > 0;
    if (returnToStart) workspace.scrollIntoView({behavior: "instant"});
    updateLocation();
  }
  toolbar.addEventListener("input", filter);
  toolbar.querySelector("#reset").addEventListener("click", () => {
    search.value = stage.value = route.value = "";
    filter();
    search.focus();
  });
  const expand = document.querySelector("#evidence");
  expand.hidden = false;
  expand.addEventListener("click", () => {
    const open = expand.getAttribute("aria-pressed") !== "true";
    for (const card of cards) card.querySelector(".proof").open = open;
    expand.setAttribute("aria-pressed", String(open));
    expand.querySelector("span").textContent = open ? "Close evidence" : "Open evidence";
  });
  toolbar.hidden = false;
  filter();

  for (const card of cards) {
    const draft = card.querySelector(".draft");
    if (!draft.textContent.trim()) continue;
    const button = document.createElement("button");
    button.className = "copy";
    button.textContent = "Copy draft";
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(draft.textContent);
        button.textContent = "Copied";
      } catch {
        const range = document.createRange();
        range.selectNodeContents(draft);
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        button.textContent = "Selected · use Ctrl/Cmd+C";
      }
      setTimeout(() => { button.textContent = "Copy draft"; }, 2500);
    });
    draft.after(button);
  }
}
