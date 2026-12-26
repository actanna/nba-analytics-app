// Player table: sorting, filtering and picking players.
// Without JavaScript the table and the Compare button still work.
const compareForm = document.querySelector("#compare-form");
if (compareForm) setUpPlayerTable(compareForm);

function setUpPlayerTable(form) {
  const min = Number(form.dataset.min);
  const max = Number(form.dataset.max);
  const body = form.querySelector("#players tbody");
  const rows = [...body.rows];
  const headers = [...form.querySelectorAll("th[data-sort]")];
  const search = form.querySelector("#search");
  const position = form.querySelector("#position");
  const minutes = form.querySelector("#minutes");
  const view = form.querySelector("#view");
  const clear = form.querySelector("#clear");
  const boxes = rows.map((row) => row.querySelector("input"));

  // Lowercase and drop accents, so "jokic" finds "Jokić".
  const simplify = (text) =>
    text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
  const searchText = new Map(
    rows.map((row) => [row, simplify(`${row.cells[1].textContent} ${row.cells[2].textContent}`)]),
  );

  function filterRows() {
    const words = simplify(search.value).split(/\s+/);
    let shown = 0;
    for (const row of rows) {
      const matches =
        words.every((word) => searchText.get(row).includes(word)) &&
        (!position.value || row.dataset.position === position.value) &&
        Number(row.dataset.minutes) >= Number(minutes.value);
      row.hidden = !matches;
      if (matches) shown += 1;
    }
    form.querySelector("#count").textContent = `${shown} of ${rows.length} players`;
  }

  function showView() {
    form.querySelector("#players").dataset.view = view.value;
  }

  function sortBy(header) {
    const isText = header.dataset.sort === "text";
    const current = header.getAttribute("aria-sort");
    const first = isText ? "ascending" : "descending";
    const second = isText ? "descending" : "ascending";
    const order = current === first ? second : first;
    const direction = order === "ascending" ? 1 : -1;
    const column = header.cellIndex;

    rows.sort((a, b) => {
      if (isText) {
        return direction * a.cells[column].textContent.localeCompare(b.cells[column].textContent);
      }
      const x = a.cells[column].dataset.value;
      const y = b.cells[column].dataset.value;
      // Missing values stay at the bottom in both directions.
      if (x === "" || y === "") return (x === "") - (y === "");
      return direction * (x - y);
    });
    body.append(...rows);
    headers.forEach((other) => other.removeAttribute("aria-sort"));
    header.setAttribute("aria-sort", order);
  }

  function updateSelection() {
    const picked = boxes.filter((box) => box.checked);
    for (const box of boxes) {
      box.disabled = !box.checked && picked.length >= max;
      box.closest("tr").classList.toggle("picked", box.checked);
    }
    const names = picked.map((box) => box.closest("tr").cells[1].textContent);
    form.querySelector("#selected").textContent = names.join(", ") || "No players picked";
    form.querySelector("#submit").disabled = picked.length < min;
    clear.hidden = picked.length === 0;
  }

  for (const header of headers) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = header.textContent;
    button.addEventListener("click", () => sortBy(header));
    header.replaceChildren(button);
  }
  search.addEventListener("input", filterRows);
  search.addEventListener("keydown", (event) => {
    if (event.key === "Enter") event.preventDefault(); // don't submit the comparison
  });
  position.addEventListener("change", filterRows);
  minutes.addEventListener("change", filterRows);
  view.addEventListener("change", showView);
  body.addEventListener("change", updateSelection);
  clear.addEventListener("click", () => {
    boxes.forEach((box) => (box.checked = false));
    updateSelection();
  });

  form.querySelector("#filters").hidden = false;
  // Browsers may restore form values on Back, so read the current state (after they do).
  const refresh = () => {
    filterRows();
    showView();
    updateSelection();
  };
  refresh();
  window.addEventListener("pageshow", refresh);
}
