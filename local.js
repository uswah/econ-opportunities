// On your computer: allows changes, kept in this browser until you save the listings file.
// On the public site: read only, with a link to suggest a listing.
{
const KEY = "econ-listing-changes";
let changes = {}, tell = null;
try { changes = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch {}
const all = () => {
  const map = new Map(window.LISTINGS.map(r => [r.id, r]));
  for (const [id, r] of Object.entries(changes)) r ? map.set(id, { ...r, id }) : map.delete(id);
  return [...map.values()];
};
const push = () => tell && tell({ docs: all().map(r => ({ id: r.id, data: () => r })) });
const change = (id, r) => {
  const next = { ...changes, [id]: r };
  localStorage.setItem(KEY, JSON.stringify(next));
  changes = next;
  push();
};
window.store = { use: async () => ({
  doc: path => { const id = path.split("/")[1]; return { set: async r => change(id, r), delete: async () => change(id, null) }; },
  collection: () => ({ onSnapshot: f => { tell = f; push(); } })
}) };
const mine = ["file:", "blob:"].includes(location.protocol) || ["localhost", "127.0.0.1"].includes(location.hostname);
addEventListener("DOMContentLoaded", () => {
  if (!mine) {
    changes = {};
    document.body.classList.add("public");
    push();
    return;
  }
  const p = document.createElement("p"), save = document.createElement("button"), undo = document.createElement("button");
  save.textContent = "Save listings file";
  undo.textContent = "Undo my changes";
  save.onclick = () => {
    const text = "// One entry per listing. Dates are YYYY-MM-DD or empty. intl: yes, no, check. state: open, watch, closed. basis: official, secondary.\nwindow.LISTINGS = [\n"
      + all().map(r => "  " + JSON.stringify(r).replace(/</g, "\\u003c")).join(",\n") + "\n];\n";
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type: "text/javascript" }));
    a.download = "listings.js";
    a.click();
  };
  undo.onclick = () => {
    if (!confirm("Remove every change made in this browser?")) return;
    localStorage.removeItem(KEY); changes = {}; push();
  };
  p.append("Local copy. Changes stay in this browser. ", save, " ", undo);
  document.getElementById("add").after(p);
});
}
