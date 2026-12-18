function initAthar() {
const motion = matchMedia("(prefers-reduced-motion: no-preference)");
const main = document.querySelector("main");
if (main && matchMedia("(hover: hover) and (pointer: fine)").matches) {
  main.onpointermove = event => {
    if (!motion.matches) return;
    const card = event.target.closest(".cards article, .metrics a, .tracking");
    if (!card) return;
    const bounds = card.getBoundingClientRect();
    card.style.setProperty("--light-x", (event.clientX - bounds.left) + "px");
    card.style.setProperty("--light-y", (event.clientY - bounds.top) + "px");
  };
}
const filters = document.querySelectorAll("[data-filter]");
const cards = document.querySelectorAll("[data-type]");
for (const button of filters) {
  button.addEventListener("click", () => {
    if (button.getAttribute("aria-pressed") === "true") return;
    for (const filter of filters) filter.setAttribute("aria-pressed", filter === button);
    for (const card of cards) {
      card.hidden = button.dataset.filter !== "all" && button.dataset.filter !== card.dataset.type;
    }
    if (motion.matches) {
      for (const card of cards) {
        if (!card.hidden) card.animate([{opacity:.5, transform:"translateY(7px)"}, {opacity:1, transform:"none"}],
          {duration:250, easing:"ease-out"});
      }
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
  const charity = document.querySelector("#charity");
  const choices = Array.from(kit.options);
  const quantity = kit.form.elements.quantity;
  function showKit() {
    const info = kit.selectedOptions[0].dataset;
    document.querySelector("#contents").textContent = info.contents;
    const stock = Number(info.stock);
    document.querySelector("#availability").textContent = stock + " kits available after reservations. " +
      (stock < quantity.valueAsNumber ? "You can still request help, but delivery will need more supplies."
                                      : "The charity reviews each request before delivery.");
  }
  charity.onchange = () => {
    kit.replaceChildren(...choices.filter(item => item.dataset.org === charity.value));
    kit.selectedIndex = 0;
    showKit();
  };
  quantity.oninput = showKit;
  kit.onchange = showKit;
  charity.onchange();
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
{
  const header = document.querySelector("header");
  window.onscroll = () => header.classList.toggle("compact", window.scrollY > 45);
  window.onscroll();

  const toggle = document.querySelector("[data-show]");
  if (toggle) toggle.onchange = () => {
    for (const input of toggle.form.querySelectorAll("[name=password],[name=confirm]")) {
      input.type = toggle.checked ? "text" : "password";
    }
  };

  for (const button of document.querySelectorAll(".pin")) {
    const note = button.nextElementSibling;
    const input = button.form.elements.coordinates;
    button.onclick = () => {
      if (input.value) {
        input.value = "";
        button.textContent = "Attach current location";
        note.textContent = "Location removed.";
        return;
      }
      const fallback = () => {
        button.disabled = false;
        note.textContent = "Use your typed address. Location is unavailable.";
      };
      if (!navigator.geolocation) return fallback();
      button.disabled = true;
      note.textContent = "Finding your location…";
      navigator.geolocation.getCurrentPosition(position => {
        const coords = position.coords;
        input.value = coords.latitude.toFixed(5) + "," + coords.longitude.toFixed(5);
        button.disabled = false;
        button.textContent = "Remove pin";
        note.textContent = "Pin attached at " + input.value;
      }, fallback, {timeout: 9000});
    };
  }

  function connectMaps() {
  for (const button of document.querySelectorAll(".showmap")) {
    button.onclick = () => {
      const existing = button.nextElementSibling;
      if (existing) {
        existing.remove();
        button.textContent = "View location map";
        return;
      }
      const [lat, lon] = button.dataset.pin.split(",").map(Number);
      const box = [lon-.01,lat-.006,lon+.01,lat+.006].join(",");
      const map = document.createElement("iframe");
      map.title = "Handover location on OpenStreetMap";
      map.referrerPolicy = "no-referrer";
      map.src = "https://www.openstreetmap.org/export/embed.html?bbox=" + box + "&layer=mapnik&marker=" + lat + "," + lon;
      button.after(map);
      button.textContent = "Hide map";
    };
  }

  }
  connectMaps();
  const bell = document.getElementById("bell");
  if (bell && !document.getElementById("view")) {
    const badge = bell.querySelector("span");
    const toast = document.getElementById("alert-toast");
    const csrf = document.querySelector(".account input[name=token]").value;
    let busy = false;
    let timeout;
    function showAlert(message) {
      toast.textContent = message;
      toast.hidden = false;
      clearTimeout(timeout);
      timeout = setTimeout(() => toast.hidden = true, 6500);
    }
    const dashboard = document.getElementById("dashboard-data");
    const sync = document.getElementById("dashboard-sync");
    function syncStatus(online) {
      if (!dashboard || !sync) return;
      sync.hidden = false;
      sync.textContent = online ? "Live" : "Reconnecting";
      sync.classList.toggle("offline", !online);
    }
    function updateDashboard(data) {
      if (dashboard.querySelector('[aria-busy="true"]')) return;
      const fragment = document.createElement("template");
      fragment.innerHTML = data.dashboard;
      const selected = dashboard.querySelector(".reviewed");
      const active = document.activeElement;
      const row = active.closest(".review-row, .task[id]");
      const action = active.closest("button")?.value;
      if (selected) {
        const next = fragment.content.getElementById(selected.id);
        if (next) {
          next.classList.add("reviewed");
          next.tabIndex = -1;
          const notice = selected.querySelector(".notice");
          if (notice) next.prepend(notice);
        }
      }
      dashboard.replaceChildren(fragment.content);
      dashboard.dataset.version = data.version;
      bindReviewActions(dashboard);
      document.getElementById("admin-search")?.oninput();
      if (row && !active.isConnected) {
        const replacement = document.getElementById(row.id);
        const control = action && replacement?.querySelector('button[value="' + action + '"]');
        (control || replacement?.querySelector("a") || replacement)?.focus({preventScroll:true});
      }
    }

    async function checkUpdates() {
      if (busy || document.hidden) return;
      busy = true;
      try {
        const query = new URLSearchParams({
          since: bell.dataset.latest, unread: bell.dataset.unread, page: bell.dataset.page,
          view: new URLSearchParams(location.search).get("view") || "all"
        });
        if (dashboard) {
          query.set("tab", dashboard.dataset.tab);
          query.set("version", dashboard.dataset.version);
          query.set("focus", document.querySelector("main").dataset.focus);
        }
        const response = await fetch("/live?" + query, {
          headers: {"X-Athar": csrf}, cache: "no-store", signal: AbortSignal.timeout(10000)
        });
        if (response.status === 401) {
          clearInterval(timer);
          location.replace("/signin");
          return;
        }
        if (!response.ok) throw Error();
        const data = await response.json();
        if (dashboard && data.dashboard) updateDashboard(data);
        if (data.activity) {
          const list = document.getElementById("activity-list");
          const fragment = document.createElement("template");
          fragment.innerHTML = data.activity;
          // Keep an expanded map when its timeline changes.
          for (const card of fragment.content.querySelectorAll("article")) {
            const contact = document.getElementById(card.id)?.querySelector(".contact");
            if (contact) card.querySelector(".contact")?.replaceWith(contact);
          }
          list.replaceChildren(fragment.content);
          connectMaps();
        }
        if (data.inbox) document.getElementById("inbox").innerHTML = data.inbox;
        if (data.message) showAlert(data.message);
        bell.dataset.latest = data.latest;
        bell.dataset.unread = data.unread;
        badge.hidden = !data.unread;
        badge.textContent = data.unread;
        bell.setAttribute("aria-label", "Notifications, " + data.unread + " unread");
        syncStatus(true);
        bell.title = "Notifications";
      } catch {
        syncStatus(false);
        bell.title = "Updates paused. Retrying automatically.";
      } finally {
        busy = false;
      }
    }
    const timer = setInterval(checkUpdates, 4000);
    document.addEventListener("visibilitychange", checkUpdates);
    window.addEventListener("pageshow", checkUpdates);
  }

  const question = document.getElementById("question");
  const output = document.getElementById("answer");
  for (const quick of document.querySelectorAll(".quick")) {
    quick.onclick = () => {
      question.elements.question.value = quick.textContent;
      question.requestSubmit();
    };
  }
  if (!document.getElementById("view")) {
    question.onsubmit = async event => {
      event.preventDefault();
      output.textContent = "Checking the ATHAR guide…";
      try {
        const response = await fetch("/assistant", {method:"POST", body:new FormData(question)});
        output.textContent = (await response.json()).reply;
      } catch {
        output.textContent = "Refresh this page and try again.";
      }
    };
  }
}

{
  const search = document.querySelector("#admin-search");
  if (search) {
    search.oninput = () => {
      const term = search.value.trim().toLowerCase();
      let count = 0;
      for (const row of document.querySelectorAll("[data-search]")) {
        row.hidden = !row.textContent.toLowerCase().includes(term);
        if (!row.hidden) count++;
      }
      document.querySelector("#matches").textContent = count + (count === 1 ? " result" : " results");
    };
    search.oninput();
  }
  for (const role of document.querySelectorAll(".choose-role")) {
    role.onchange = () => {
      role.form.querySelector("fieldset").hidden = role.value !== "member";
      role.form.querySelector(".role-note").textContent = role.value === "admin"
        ? "Full access to all organizations, private requests and user accounts."
        : role.value === "member" ? "Members can only see their own activity."
        : "Staff can manage records for this organization only.";
    };
    role.onchange();
  }
}

// Keep the reviewed record in view after the server commits the change.
const focusId = document.querySelector("main")?.dataset.focus;
const reviewed = document.getElementById("request-" + focusId);
if (reviewed) {
  const notice = document.querySelector(".notice");
  if (notice) reviewed.prepend(notice);
  reviewed.classList.add("reviewed");
  reviewed.tabIndex = -1;
  reviewed.focus({preventScroll:true});
  reviewed.scrollIntoView({block:"center"});
}
function bindReviewActions(root) {
for (const form of root.querySelectorAll(".review-actions")) {
  form.onsubmit = event => {
    if (form.getAttribute("aria-busy") === "true") {
      event.preventDefault();
      return;
    }
    const button = event.submitter;
    if (!button) return;
    if (button.value === "decline" && !confirm(atharText("Decline this request?"))) {
      event.preventDefault();
      return;
    }
    form.setAttribute("aria-busy", "true");
    button.textContent = button.value === "approve" ? "Approving…" : "Saving…";
  };
}
}
bindReviewActions(document);
window.onpageshow = event => {
  if (event.persisted && document.querySelector(".review-actions, .reviewed, .dashboard")) {
    location.reload();
  }
};
}
if (!document.getElementById("view")) initAthar();
