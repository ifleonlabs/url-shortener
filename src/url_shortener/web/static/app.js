"use strict";

const $ = (id) => document.getElementById(id);
const els = {
  form: $("shorten-form"),
  url: $("url"),
  alias: $("alias"),
  status: $("status"),
  links: $("links"),
  empty: $("empty"),
};

els.form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const body = { url: els.url.value.trim() };
  const alias = els.alias.value.trim();
  if (alias) body.alias = alias;
  try {
    setStatus("Shortening…");
    const res = await fetch("/api/links", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      throw new Error(data.detail || `Request failed (${res.status}).`);
    }
    const link = await res.json();
    els.form.reset();
    setStatus(`Created ${link.short_url}`);
    await load();
  } catch (err) {
    setStatus(err.message, true);
  }
});

function setStatus(msg, isError = false) {
  els.status.hidden = !msg;
  els.status.textContent = msg || "";
  els.status.classList.toggle("error", isError);
}

async function load() {
  const res = await fetch("/api/links");
  const links = await res.json();
  els.links.innerHTML = "";
  els.empty.hidden = links.length > 0;
  links.forEach((link) => els.links.appendChild(linkNode(link)));
}

function linkNode(link) {
  const el = document.createElement("div");
  el.className = "link";

  const main = document.createElement("div");
  main.className = "link-main";

  const short = document.createElement("div");
  short.className = "link-short";
  const a = document.createElement("a");
  a.href = link.short_url;
  a.target = "_blank";
  a.rel = "noopener";
  a.textContent = link.short_url.replace(/^https?:\/\//, "");
  short.appendChild(a);

  const copy = document.createElement("button");
  copy.className = "icon-btn";
  copy.textContent = "Copy";
  copy.title = "Copy short URL";
  copy.addEventListener("click", async () => {
    await navigator.clipboard.writeText(link.short_url);
    copy.textContent = "Copied!";
    setTimeout(() => (copy.textContent = "Copy"), 1200);
  });
  short.appendChild(copy);
  main.appendChild(short);

  const target = document.createElement("div");
  target.className = "link-target";
  target.textContent = link.target_url;
  target.title = link.target_url;
  main.appendChild(target);

  const clicks = document.createElement("span");
  clicks.className = "clicks";
  clicks.innerHTML = `${link.clicks} <small>clicks</small>`;

  const del = document.createElement("button");
  del.className = "icon-btn danger";
  del.textContent = "🗑";
  del.title = "Delete";
  del.addEventListener("click", async () => {
    await fetch(`/api/links/${encodeURIComponent(link.code)}`, { method: "DELETE" });
    await load();
  });

  el.append(main, clicks, del);
  return el;
}

load();
