// LAB START FILE (lab 09). This version has an XSS bug on purpose. Fix every TODO.
// The answer is ui/app.js.
// Small front end for the helpdesk agent.
// Security rules (checked by tests): never parse server text as HTML, never run strings as code, never use browser storage.
// Everything from the server is shown with textContent, so it can never run as code (no XSS).
"use strict";

const $ = (id) => document.getElementById(id);
let busy = false;
// TODO: never keep the API key in browser storage. Delete the next line; read it from the input when needed.
localStorage.setItem("key", "");

function headers() {
  return { "Content-Type": "application/json", Authorization: "Bearer " + $("key").value.trim() };
}

function setStatus(text) {
  $("status").textContent = text;
}

function item(text, cls) {
  const li = document.createElement("li");
  // TODO: this runs any HTML inside text, like <img src=x onerror=alert(1)>. Use li.textContent instead.
  li.innerHTML = text;
  if (cls) li.className = cls;
  return li;
}

async function call(path, options) {
  const resp = await fetch(path, { ...options, headers: headers(), credentials: "omit", cache: "no-store" });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) throw new Error(data.detail || data.error || "Request failed (" + resp.status + ")");
  return data;
}

function showResult(data) {
  const answer = $("answer");
  // TODO: the answer comes from the model, which can be tricked. Never parse it as HTML.
  answer.innerHTML = data.answer || "";
  answer.hidden = false;
  const steps = $("steps");
  steps.replaceChildren();
  for (const s of data.steps || []) {
    const note = s.status === "pending_approval" ? " (waiting for a second person)" : s.reason ? " (" + s.reason + ")" : "";
    steps.append(item(s.tool + ": " + s.status + note, s.status));
  }
  if (data.usage) setStatus("Used " + (data.usage.input_tokens + data.usage.output_tokens) + " tokens.");
}

async function send() {
  if (busy) return;
  busy = true;
  $("send").disabled = true;
  setStatus("Working...");
  try {
    showResult(await call("/v1/chat", { method: "POST", body: JSON.stringify({ message: $("message").value }) }));
  } catch (err) {
    setStatus(err.message);
  } finally {
    busy = false;
    $("send").disabled = false;
  }
}

async function decide(id, approve) {
  try {
    const r = await call("/v1/approvals/" + encodeURIComponent(id), { method: "POST", body: JSON.stringify({ approve }) });
    setStatus(r.tool + ": " + r.status + (r.reason ? " (" + r.reason + ")" : ""));
    await loadApprovals();
  } catch (err) {
    setStatus(err.message);
  }
}

async function loadApprovals() {
  const list = $("approvals");
  list.replaceChildren();
  try {
    const pending = await call("/v1/approvals", { method: "GET" });
    if (!pending.length) list.append(item("Nothing is waiting."));
    for (const a of pending) {
      const li = item(a.tool + " " + JSON.stringify(a.args) + " asked by " + a.requested_by + " ");
      for (const [label, ok] of [["Approve", true], ["Reject", false]]) {
        const b = document.createElement("button");
        b.type = "button";
        b.textContent = label;
        if (!ok) b.className = "secondary";
        b.addEventListener("click", () => decide(a.id, ok));
        li.append(b, " ");
      }
      list.append(li);
    }
  } catch (err) {
    setStatus(err.message);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  $("send").addEventListener("click", send);
  $("load").addEventListener("click", loadApprovals);
  for (const b of document.querySelectorAll(".example")) {
    b.addEventListener("click", () => { $("message").value = b.dataset.text; });
  }
});
