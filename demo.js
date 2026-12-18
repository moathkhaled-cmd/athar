// Keep the worker and its Python templates on the same release as this page.
const release = new URL(document.currentScript.src).search;
const worker = new Worker("worker.js" + release);
const view = document.getElementById("view");
const role = document.getElementById("role");
const guide = document.getElementById("guide");
let page = "/";
let anchor = "";

function navigate(path, fields, account) {
  const url = new URL(path, location.origin);
  if (url.pathname === "/" && url.hash === "#needs") {
    url.pathname = "/give";
    url.hash = "";
  }
  anchor = url.hash;
  role.disabled = true;
  view.inert = true;
  view.setAttribute("aria-busy", "true");
  worker.postMessage({path: url.pathname + url.search, fields, method: fields ? "POST" : "GET", role: account});
}

function failed() {
  view.inert = false;
  view.setAttribute("aria-busy", "false");
  view.innerHTML = '<section class="panel narrow"><h2>Session unavailable</h2><p>Check your connection and reload to retry. The browser needs access to jsDelivr.</p><a href="https://github.com/moathkhaled-cmd/athar">Open the local setup guide</a></section>';
}
worker.onerror = failed;
worker.onmessage = ({data}) => {
  if (data.error) return failed();
  if (data.path.startsWith("/assistant")) {
    document.getElementById("answer").textContent = JSON.parse(data.html).reply;
    role.disabled = false;
    view.inert = false;
    view.setAttribute("aria-busy","false");
    return;
  }
  page = data.path;
  role.value = data.role;
  const doc = new DOMParser().parseFromString(data.html.replaceAll('src="/static/', 'src="static/'), "text/html");
  const targetId = anchor.slice(1);
  function showPage() {
    role.disabled = false;
    document.title = doc.title;
    view.replaceChildren(...doc.body.childNodes);
    view.inert = false;
    view.setAttribute("aria-busy", "false");
    const target = document.getElementById(targetId);
    if (target) {
      target.classList.add("focused");
      target.scrollIntoView({behavior:"instant"});
    } else {
      window.scrollTo({top:0, behavior:"instant"});
    }
    initAthar();
  }
  // Capture the old screen before swapping it, keeping the header steady.
  const motion = matchMedia("(prefers-reduced-motion: no-preference)").matches;
  if (motion && document.startViewTransition && view.querySelector("main")) {
    document.startViewTransition(showPage);
  } else {
    showPage();
    if (motion) view.querySelector("main")?.animate(
      [{opacity:.4, transform:"translateY(9px)"}, {opacity:1, transform:"none"}],
      {duration:270, easing:"ease-out"}
    );
  }
};

view.addEventListener("click", event => {
  const link = event.target.closest("a");
  if (!link || link.target === "_blank") return;
  event.preventDefault();
  navigate(link.getAttribute("href"));
});
view.addEventListener("submit", event => {
  if (event.defaultPrevented) return;
  event.preventDefault();
  const form = event.target;
  const data = new FormData(form, event.submitter);
  if (form.id === "question") {
    navigate("/assistant", Object.fromEntries(data));
    return;
  }
  form.closest("dialog")?.close();
  navigate(form.getAttribute("action") || page, Object.fromEntries(data));
});
role.onchange = () => navigate(role.value === "Admin" ? "/admin" : ["Hospital","Charity","Westside"].includes(role.value) ? "/manage" : role.value === "Noor" ? "/activity" : "/", null, role.value);
document.getElementById("reset").onclick = () => {
  if (confirm(atharText("Start a fresh demo and discard this tab’s changes?"))) location.reload();
};
document.getElementById("tips").onclick = () => guide.showModal();
document.getElementById("close").onclick = () => guide.close();
navigate("/", null, "Sami");
