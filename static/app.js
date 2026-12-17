{
const filters = document.querySelectorAll("[data-filter]");
const cards = document.querySelectorAll("[data-type]");
for (const button of filters) {
  button.addEventListener("click", () => {
    for (const filter of filters) filter.setAttribute("aria-pressed", filter === button);
    for (const card of cards) {
      card.hidden = button.dataset.filter !== "all" && button.dataset.filter !== card.dataset.type;
    }
    document.querySelector("#empty").hidden = Array.from(cards).some(card => !card.hidden);
  });
}

for (const button of document.querySelectorAll("[data-open]")) {
  button.onclick = () => document.getElementById(button.dataset.open).showModal();
}
for (const button of document.querySelectorAll("[data-close]")) {
  button.onclick = () => button.closest("dialog").close();
}
for (const button of document.querySelectorAll("[data-dismiss]")) {
  button.onclick = () => button.parentElement.remove();
}

const kit = document.querySelector("#kit");
if (kit) {
  kit.onchange = () => {
    document.querySelector("#contents").textContent = kit.selectedOptions[0].dataset.contents;
  };
}

for (const form of document.querySelectorAll(".receipt")) {
  const input = form.elements.quantity;
  input.oninput = () => {
    const missing = Number(input.max) - input.valueAsNumber;
    form.querySelector("output").textContent = input.validity.valid && missing > 0
      ? missing + " fewer than offered. Further deliveries need a new offer." : "";
  };
}

for (const button of document.querySelectorAll("button[value=fulfill],button[value=retire],button[value=close]")) {
  button.onclick = () => confirm(button.textContent + "?");
}
}
