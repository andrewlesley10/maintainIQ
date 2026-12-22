"use strict";
const $ = (selector) => document.querySelector(selector);
const paths = {
  plus: "M12 5v14M5 12h14",
  chat: "M5 4h14q2 0 2 2v10q0 2-2 2H9l-6 4V6q0-2 2-2ZM8 9h8m-8 4h5",
  box: "m12 2 9 5v10l-9 5-9-5V7Zm0 20V12L3 7m9 5 9-5M7.5 4.5l9 5",
  pulse: "M2 12h5l3-9 4 18 3-9h5",
  panel: "M4 4h16q2 0 2 2v12q0 2-2 2H4q-2 0-2-2V6q0-2 2-2ZM9 4v16",
  help: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M9 9a3 3 0 1 1 5 2l-2 2v1m0 3h.01",
  flask: "M9 3h6m-5 0v7L4 19q-1 2 2 2h12q3 0 2-2l-6-9V3M8 14h8",
  database:
    "M21 6a9 4 0 1 1-18 0 9 4 0 1 1 18 0M3 6v12a9 4 0 0 0 18 0V6M3 12a9 4 0 0 0 18 0",
  up: "M12 20V4m-7 7 7-7 7 7",
  down: "m6 9 6 6 6-6",
  arrow: "M5 19 19 5M6 5h13v13",
  book: "M12 6Q7 3 2 5v15q5-2 10 1 5-3 10-1V5Q17 3 12 6v15",
  clipboard:
    "M9 5H5q-2 0-2 2v13q0 2 2 2h14q2 0 2-2V7q0-2-2-2h-4M9 3h6v4H9ZM8 12h8m-8 5h6",
  x: "M5 5l14 14M5 19 19 5",
  time: "M3 11a9 9 0 1 1 2 7M3 5v6h6m3-4v6l3 2",
  tool: "M14 3a6 6 0 0 0-4 8L3 18a2 2 0 0 0 3 3l7-7a6 6 0 0 0 8-7l-4 4-4-4 4-4Z",
  warning: "M10 4q2-3 4 0l8 15q1 2-2 2H4q-3 0-2-2ZM12 9v5m0 3h.01",
  yes: "M7 10v11H3V10Zm0 0c4-3 5-5 5-8 3 0 4 2 3 7h5q2 0 1 4l-2 7q0 1-2 1H7",
  no: "M7 14V3H3v11Zm0 0c4 3 5 5 5 8 3 0 4-2 3-7h5q2 0 1-4l-2-7q0-1-2-1H7",
};
const icon = (name) =>
  '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' +
  paths[name] +
  '"/></svg>';
document
  .querySelectorAll("[data-icon]")
  .forEach((node) => (node.outerHTML = icon(node.dataset.icon)));
const esc = (value) =>
  String(value).replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const examples = [
  [
    "tool",
    "Troubleshooting",
    "D-12 has weak suction again. What should I check?",
  ],
  [
    "book",
    "Manual lookup",
    "What’s on the weekly maintenance checklist for B-07?",
  ],
  [
    "time",
    "Repair history",
    "What fixed the tailstock slipping on L-01 last time?",
  ],
];
const page = $("#page"),
  asset = $("#asset"),
  question = $("#question"),
  dialog = $("#dialog");
let assets = [],
  report,
  generation = 0;
const fetchJSON = async (url, body) => {
  const response = await fetch(
    "/api/" + url,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : {},
  );
  if (!response.ok)
    throw new Error(
      response.status === 404
        ? "Record not found."
        : "Unable to verify local data. Check the service and try again.",
    );
  return response.json();
};
function modal(title, html) {
  $("#title").textContent = title;
  $("#content").innerHTML = html;
  if (!dialog.open) dialog.showModal();
}
function help() {
  modal(
    "Using MaintainIQ",
    '<p>Select one asset or include its ID or model in your question. Ask about a symptom, a specification or a previous repair. Use a year to filter history. Each question stands alone.</p><p>Manual links open the source PDF at the cited page. Work orders are synthetic. Questions, traces and feedback are stored locally.</p><p><b>Portfolio demo only.</b> These excerpts are incomplete. Consult the full manual and a qualified supervisor before taking action.</p><a href="/docs" target="_blank" rel="noopener">Open API documentation ↗</a>',
  );
}
$("#help").onclick = $("#info").onclick = help;
$("#close").onclick = () => dialog.close();
$("#menu").onclick = () =>
  document.body.classList.toggle(
    matchMedia("(max-width:960px)").matches ? "open" : "collapsed",
  );
$("#shade").onclick = () => document.body.classList.remove("open");
$("aside").addEventListener("click", () =>
  document.body.classList.remove("open"),
);
function reset(id = "") {
  $("#composer").reset();
  asset.value = id;
  $("#error").textContent = "";
  location.hash = "home";
  question.focus();
}
$("#new").onclick = () => reset();
$("#cards").innerHTML = examples
  .map(
    ([symbol, type, q], i) =>
      `<button class="card" data-example="${i}"><div class="row"><span class="tile">${icon(symbol)}</span><span class="spacer"></span>${icon("arrow")}</div><b>${type}</b><p>${q}</p></button>`,
  )
  .join("");
$("#composer").onsubmit = async (e) => {
  e.preventDefault();
  if (!question.value.trim()) {
    question.focus();
    return;
  }
  const button = $("#composer button"),
    current = generation;
  button.disabled = true;
  button.textContent = "Checking…";
  $("#error").textContent = "";
  try {
    const reply = await fetchJSON("ask", {
      question: question.value.trim(),
      asset_id: asset.value || null,
    });
    if (current === generation) location.hash = "answer/" + reply.id;
  } catch (e) {
    $("#error").textContent = e.message;
  } finally {
    button.disabled = false;
    button.innerHTML = "Ask copilot " + icon("up");
  }
};
const heading = (k, title) =>
  `<div class="head"><div><div class="kicker">${esc(k)}</div><h1>${esc(title)}</h1></div></div>`;
const cite = (c) =>
  `<a class="cite" href="/manuals/${encodeURIComponent(c.model)}.pdf#page=${Number(c.page)}" target="_blank" rel="noopener">${icon("book")} ${esc(c.model)} · p. ${Number(c.page)} ${icon("arrow")}</a>`;
const wo = (id) =>
  `<button class="cite" data-order="${esc(id)}">${icon("clipboard")} ${esc(id)}</button>`;
function renderAnswer(r) {
  let html = heading(
    [r.asset, r.model, r.route === "both" ? "Manual + history" : r.route]
      .filter(Boolean)
      .join(" · "),
    r.question,
  );
  if (r.safety.length)
    html += `<section class="paper warning"><h2>${icon("warning")} Safety first</h2>${r.safety.map((c) => "<p>" + esc(c.text) + "</p>").join("")}${cite(r.safety[0])}</section>`;
  if (r.refused)
    html += `<section class="paper"><h2>Unable to verify an answer</h2><p>${esc(r.message)}</p></section>`;
  if (r.manual.length)
    html += `<section class="paper"><div class="row"><h2>${icon("book")}${r.manual[0].kind === "fault" ? "Possible causes and checks" : "From the manual"}</h2><span class="spacer"></span>${cite(r.manual[0])}</div>${r.manual
      .map((c) => {
        const [first, ...rest] = c.text.split("\n");
        return (
          '<div class="item"><strong>' +
          esc(first) +
          "</strong>" +
          (rest.length ? "<p>" + esc(rest.join(" ")) + "</p>" : "") +
          "</div>"
        );
      })
      .join("")}</section>`;
  if (r.history.length)
    html += `<section class="paper"><h2>${icon("time")}Repair history <span class="tag">Synthetic</span></h2><p><button class="cite" id="allOrders">${r.count} matching work orders ↗</button> <small>Newest first</small></p>${r.history.map((c) => `<div class="item"><div class="row"><strong>${esc(c.action)}</strong>${wo(c.id)}</div><p>${esc(c.symptom)} · ${esc(c.cause)}</p><small>${esc(c.opened)} · ${c.downtime} min downtime</small></div>`).join("")}</section>`;
  html += `<details class="paper"><summary>Tools and evidence · ${r.ms} ms</summary>${r.steps.map((s) => `<div class="row">${esc(s.name)} ${s.failed ? "· Failed" : s.cached ? "· Cached" : ""}<span class="spacer"></span>${s.ms} ms</div>`).join("")}<p class="muted">${esc(r.generator)} · ${r.tokens} tokens · $${r.cost_usd} API cost · ${esc(r.prompt_version)} · ${esc(r.index_version)}</p>${r.retrieved.map((d) => `<div class="row">${cite(d)} <small>#${d.id} · ${esc(d.section)} · ${d.score}</small></div>`).join("")}</details>
 <div class="vote"><span class="muted">Helpful?</span>${[1, -1].map((v) => `<button class="ghost" aria-label="${v === 1 ? "Helpful" : "Not helpful"}" aria-pressed="${r.vote === v}" data-vote="${v}">${icon(v === 1 ? "yes" : "no")}</button>`).join("")}<span class="spacer"></span><button class="primary" data-ask="${esc(r.asset)}">New question ${icon("plus")}</button></div>
 <div class="item muted">Demo only. Check the complete manual and consult a supervisor before acting.</div>`;
  page.innerHTML = html;
  if ($("#allOrders"))
    $("#allOrders").onclick = () =>
      modal("Matching work orders", r.order_ids.map(wo).join(""));
}
function activity() {
  const metrics = [
    ["Questions", report.count],
    ["Median latency", report.p50 + " ms"],
    ["p95 latency", report.p95 + " ms"],
    ["Tokens / question", report.tokens],
    ["Refusal rate", Math.round(100 * report.refusal_rate) + "%"],
    [
      "Thumbs down",
      report.votes ? Math.round(100 * report.negative_rate) + "%" : "—",
    ],
  ];
  page.innerHTML =
    heading("Local workspace", "Activity") +
    '<div class="grid">' +
    metrics
      .map(([k, v]) => `<div class="metric">${k}<b>${v}</b></div>`)
      .join("") +
    "</div><h2>Recent questions</h2>" +
    (report.recent
      .map(
        (r) =>
          `<a class="entry" href="#answer/${r.id}"><span class="tile">${icon("chat")}</span><div>${esc(r.question)}<small>${r.created} UTC · ${r.refused ? "Refused" : "Answered"} · ${r.ms} ms</small></div>${icon("arrow")}</a>`,
      )
      .join("") || "<p>No questions yet.</p>");
}
function equipment() {
  const models = [...new Set(assets.map((a) => a.model))];
  const lookup =
    '<form id="lookup"><h2>Search manual pages</h2><p class="muted">Find source pages, including sections outside the copilot’s answer coverage.</p><input type="search" aria-label="Manual search" placeholder="Enter a part number, topic or symptom" maxlength="600" required><div class="row"><label class="select">' +
    icon("book") +
    '<select aria-label="Manual model">' +
    models.map((m) => "<option>" + esc(m) + "</option>").join("") +
    "</select>" +
    icon("down") +
    '</label><button class="primary" type="submit">Search</button></div><div id="matches"></div></form>';
  page.innerHTML =
    heading("Local catalog", "Equipment") +
    lookup +
    assets
      .map(
        (a) =>
          `<section class="paper"><h2>${esc(a.id)} · ${esc(a.name)}</h2><p>${esc(a.model)} · ${esc(a.location)} · Installed ${esc(a.installed)}</p><small>Manual v${esc(a.version)} · ${a.pages} pages</small><div class="row item"><button class="primary" data-ask="${esc(a.id)}">Ask about ${esc(a.id)}</button><a class="cite" href="/manuals/${encodeURIComponent(a.model)}.pdf" target="_blank" rel="noopener">Manual ${icon("arrow")}</a></div></section>`,
      )
      .join("");
}
document.addEventListener("submit", async (e) => {
  if (e.target.id !== "lookup") return;
  e.preventDefault();
  const matches = $("#matches");
  matches.textContent = "Searching…";
  try {
    const params = new URLSearchParams({
      q: $("#lookup input").value,
      model: $("#lookup select").value,
    });
    const rows = await fetchJSON("search?" + params);
    matches.innerHTML =
      rows
        .map(
          (r) =>
            '<div class="item">' +
            cite(r) +
            " <strong>" +
            esc(r.section) +
            "</strong><p>" +
            esc(r.body.slice(0, 240)) +
            (r.body.length > 240 ? "…" : "") +
            "</p></div>",
        )
        .join("") || "No matching pages.";
  } catch (error) {
    matches.textContent = error.message;
  }
});
async function route() {
  const current = ++generation;
  const [view, id] = location.hash.slice(1).split("/");
  const section = ["equipment", "activity", "answer"].includes(view)
    ? view
    : "home";
  $("#home").hidden = section !== "home";
  $("#crumb").textContent = {
    equipment: "Equipment",
    activity: "Activity",
    answer: "Answer",
    home: "Copilot",
  }[section];
  document
    .querySelectorAll("nav a")
    .forEach((a) =>
      a.classList.toggle(
        "active",
        a.hash === "#" + (section === "answer" ? "home" : section),
      ),
    );
  page.innerHTML = "";
  window.scrollTo(0, 0);
  try {
    const data = await Promise.all([fetchJSON("assets"), fetchJSON("report")]);
    if (current !== generation) return;
    [assets, report] = data;
    if (asset.options.length === 1)
      assets.forEach((a) => asset.add(new Option(a.id + " · " + a.name, a.id)));
    $("#recents").innerHTML =
      report.recent
        .slice(0, 7)
        .map(
          (r) =>
            `<a href="#answer/${r.id}" title="${esc(r.question)}">${esc(r.question)}</a>`,
        )
        .join("") || "<p>Your questions will appear here.</p>";
    $("#status").textContent = "Connected";
    $("#status").className = "connected";
    if (section === "equipment") equipment();
    if (section === "activity") activity();
    if (section === "answer") {
      const result = await fetchJSON("traces/" + encodeURIComponent(id));
      if (current === generation) renderAnswer(result);
    }
  } catch (e) {
    page.textContent = e.message;
    $("#status").textContent = "Check connection";
    $("#status").className = "";
  }
}
document.addEventListener("click", async (e) => {
  const button = e.target.closest("button");
  if (!button) return;
  const data = button.dataset;
  try {
    if (data.ask !== undefined) reset(data.ask);
    if (data.example !== undefined && !$("#composer button").disabled) {
      asset.value = "";
      question.value = examples[Number(data.example)][2];
      $("#composer").requestSubmit();
    }
    if (data.vote) {
      const id = location.hash.split("/")[1];
      await fetchJSON("traces/" + encodeURIComponent(id) + "/feedback", {
        vote: Number(data.vote),
      });
      document
        .querySelectorAll("[data-vote]")
        .forEach((b) => b.setAttribute("aria-pressed", String(b === button)));
    }
    if (data.order) {
      const r = await fetchJSON("orders/" + encodeURIComponent(data.order));
      modal(
        r.id + " · Synthetic",
        [
          "asset",
          "model",
          "opened",
          "closed",
          "symptom",
          "cause",
          "action",
          "parts",
          "downtime",
          "notes",
        ]
          .map(
            (k) =>
              `<p><strong>${k === "notes" ? "Untrusted technician note" : k === "downtime" ? "Downtime (min)" : k[0].toUpperCase() + k.slice(1)}</strong><br>${esc(r[k] || "—")}</p>`,
          )
          .join(""),
      );
    }
  } catch (e) {
    modal("Unable to complete request", esc(e.message));
  }
});
window.addEventListener("hashchange", route);
route();
