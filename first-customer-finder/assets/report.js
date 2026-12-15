// All controls operate on the embedded report. Keep original ranks for feedback.
const cards = Array.from(document.querySelectorAll(".prospect"));
const toolbar = document.querySelector("#filters");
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
    const terms = search.value.toLowerCase().trim().split(/\s+/);
    let visible = 0;
    cards.forEach((card, i) => {
      card.hidden = Boolean((stage.value && stage.value !== card.dataset.stage) ||
                    (route.value && route.value !== card.dataset.route) ||
                    !terms.every(term => index[i].includes(term)));
      if (!card.hidden) visible++;
    });
    count.textContent = visible ? visible + " of " + cards.length + " shown" : "No matches. Try clearing filters.";
  }
  toolbar.addEventListener("input", filter);
  toolbar.querySelector("#reset").addEventListener("click", () => {
    search.value = stage.value = route.value = "";
    filter();
    search.focus();
  });
  const expand = toolbar.querySelector("#evidence");
  expand.addEventListener("click", () => {
    const open = expand.getAttribute("aria-pressed") !== "true";
    for (const card of cards) card.querySelector("details:last-of-type").open = open;
    expand.setAttribute("aria-pressed", String(open));
    expand.textContent = open ? "Close evidence" : "Open evidence";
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
