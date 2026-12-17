const $ = (s) => document.querySelector(s);

function h(tag, props = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === "class") el.className = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (v !== false && v != null) el.setAttribute(k, v === true ? "" : v);
  }
  el.append(...kids.flat().filter((k) => k != null && k !== false));
  return el;
}

let config, products = [];
const money = (n) => `${config.currency}${Number(n).toLocaleString("en-ZA")}`;
const onSale = (p) => p.sale_price != null && p.price != null && p.sale_price < p.price;
const effective = (p) => (onSale(p) ? p.sale_price : p.price);

function priceEl(p) {
  if (p.price == null) return h("span", { class: "price" }, "Ask for price");
  if (onSale(p)) return h("span", { class: "price" }, h("s", {}, money(p.price)), h("span", { class: "now" }, money(p.sale_price)));
  return h("span", { class: "price" }, money(p.price));
}

function card(p) {
  const [a, b] = p.images;
  return h("button", { class: "card", type: "button", onclick: () => openProduct(p) },
    h("span", { class: "photo" },
      a && h("img", { src: a, alt: p.name, loading: "lazy" }),
      b && h("img", { class: "alt", src: b, alt: "", loading: "lazy" }),
      p.status === "sold_out" ? h("span", { class: "tag" }, "Sold out") : onSale(p) && h("span", { class: "tag sale" }, "Sale")),
    h("span", { class: "info" }, h("span", { class: "name" }, p.name), priceEl(p)));
}

function visible() {
  const q = $("#q").value.trim().toLowerCase(), size = $("#size").value, brand = $("#brandFilter").value, sort = $("#sort").value;
  let list = products.filter((p) =>
    (!q || `${p.name} ${p.brand || ""}`.toLowerCase().includes(q)) &&
    (!size || (p.sizes || []).includes(size)) &&
    (!brand || p.brand === brand));
  if (sort === "new") list = list.slice().reverse();
  else list.sort((x, y) => (sort === "low" ? 1 : -1) * ((effective(x) ?? Infinity) - (effective(y) ?? Infinity)) || 0);
  return list;
}

function render() {
  const list = visible();
  $("#grid").replaceChildren(...list.map(card));
  $("#count").textContent = products.length ? `${list.length} ${list.length === 1 ? "pair" : "pairs"}` : "";
  const empty = $("#empty");
  empty.hidden = list.length > 0;
  empty.textContent = products.length
    ? "No pairs match those filters. Clear the search or pick another size."
    : "No shoes in the store yet. Upload a zip of photos to the incoming folder to add the first pairs.";
}

function buildFilters() {
  const sizes = [...new Set(products.flatMap((p) => p.sizes || []))].sort((a, b) => parseFloat(a) - parseFloat(b));
  $("#size").append(...sizes.map((s) => h("option", { value: s }, `${config.sizeLabel} ${s}`)));
  const brands = [...new Set(products.map((p) => p.brand).filter(Boolean))].sort();
  if (brands.length) {
    $("#brandFilter").hidden = false;
    $("#brandFilter").append(...brands.map((b) => h("option", { value: b }, b)));
  }
}

function openProduct(p) {
  const dlg = $("#dialog");
  let size = "";
  const soldOut = p.status === "sold_out";
  const main = h("img", { src: p.images[0] || "", alt: p.name });
  const order = h("button", { class: "order", type: "button", disabled: true }, soldOut ? "Sold out" : "Pick a size");
  const sizeBtns = (p.sizes || []).map((s) => h("button", {
    type: "button", "aria-pressed": "false", disabled: soldOut,
    onclick: () => {
      size = s;
      sizeBtns.forEach((b) => b.setAttribute("aria-pressed", String(b.textContent === s)));
      order.disabled = false;
      order.textContent = "Order on WhatsApp";
    },
  }, s));
  order.addEventListener("click", () => {
    const price = p.price == null ? "" : `\n${money(effective(p))}`;
    const text = `Hi ${config.storeName}! I'd like to order:\n${p.name} (${config.sizeLabel} ${size})${price}\n${location.href.split("#")[0]}#${p.id}`;
    window.open(`https://wa.me/${config.whatsapp}?text=${encodeURIComponent(text)}`, "_blank", "noopener");
  });
  dlg.replaceChildren(h("div", { class: "sheet" },
    h("button", { class: "close", type: "button", onclick: () => dlg.close() }, "Close"),
    h("div", { class: "gallery" }, main,
      p.images.length > 1 && h("div", { class: "thumbs" },
        p.images.map((src) => h("button", { type: "button", "aria-label": "Show photo", onclick: () => (main.src = src) }, h("img", { src, alt: "" }))))),
    h("div", { class: "detail" },
      h("h2", {}, p.name),
      p.brand && h("p", { class: "brandline" }, p.brand),
      priceEl(p),
      p.description && h("p", { class: "desc" }, p.description),
      h("p", { class: "label" }, `Size (${config.sizeLabel})`),
      h("div", { class: "sizes" }, sizeBtns),
      order)));
  dlg.showModal();
  history.replaceState(null, "", `#${p.id}`);
}

async function init() {
  try {
    const [c, d] = await Promise.all([
      fetch("config.json", { cache: "no-cache" }).then((r) => r.json()),
      fetch("data/products.json", { cache: "no-cache" }).then((r) => r.json()),
    ]);
    config = c;
    products = d.products || [];
  } catch (e) {
    $("#empty").hidden = false;
    $("#empty").textContent = "Could not load the store data. If you opened index.html straight from a folder, run a local server instead (see the README).";
    return;
  }
  document.title = `${config.storeName}: ${config.tagline}`;
  $("#brand").textContent = config.storeName;
  $("#tagline").textContent = config.tagline;
  $("#note").textContent = config.orderNote || "";
  buildFilters();
  ["#q", "#size", "#brandFilter", "#sort"].forEach((s) => $(s).addEventListener("input", render));
  $("#dialog").addEventListener("click", (e) => { if (e.target === e.currentTarget) e.currentTarget.close(); });
  $("#dialog").addEventListener("close", () => history.replaceState(null, "", location.pathname + location.search));
  render();
  const deep = products.find((p) => p.id === location.hash.slice(1));
  if (deep) openProduct(deep);
}
init();
