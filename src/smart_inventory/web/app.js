const state = { items: [], movements: [] };
const money = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
const number = new Intl.NumberFormat("en-US");

function labelStatus(status) {
  return status.replaceAll("-", " ");
}

function renderInventory() {
  const search = document.querySelector("#search").value.trim().toLowerCase();
  const status = document.querySelector("#status-filter").value;
  const items = state.items.filter((item) => {
    const text = `${item.name} ${item.sku} ${item.supplier} ${item.category}`.toLowerCase();
    return text.includes(search) && (status === "all" || item.status === status);
  });
  document.querySelector("#inventory-table").innerHTML = items.length ? items.map((item) => `
    <tr>
      <td class="product"><strong>${item.name}</strong><small>${item.sku} · ${item.category}</small></td>
      <td>${item.location}</td>
      <td><span class="quantity">${number.format(item.quantity_on_hand)}</span></td>
      <td><span class="status ${item.status}">${labelStatus(item.status)}</span></td>
      <td>${item.reorder_quantity ? `<strong>${number.format(item.reorder_quantity)}</strong>` : "—"}</td>
    </tr>`).join("") : `<tr><td colspan="5" class="empty">No products match this view.</td></tr>`;
}

function renderReorders() {
  const queue = state.items.filter((item) => item.reorder_quantity > 0)
    .sort((a, b) => (a.quantity_on_hand / a.target_stock) - (b.quantity_on_hand / b.target_stock));
  document.querySelector("#queue-count").textContent = `${queue.length} item${queue.length === 1 ? "" : "s"}`;
  document.querySelector("#reorder-list").innerHTML = queue.length ? queue.map((item) => {
    const fill = Math.max(0, Math.min(100, (item.quantity_on_hand / item.target_stock) * 100));
    return `<div class="reorder">
      <div class="reorder-top"><strong>${item.name}</strong><b>+${item.reorder_quantity}</b></div>
      <p>${item.quantity_on_hand} on hand · target ${item.target_stock} · ${item.supplier}</p>
      <div class="bar"><i class="${item.quantity_on_hand === 0 ? "empty-bar" : ""}" style="width:${fill}%"></i></div>
    </div>`;
  }).join("") : `<p class="empty">Everything is sufficiently stocked.</p>`;
}

function renderMovements() {
  document.querySelector("#movement-list").innerHTML = state.movements.length ? state.movements.slice(0, 9).map((item) => {
    const positive = item.quantity > 0;
    const icon = item.movement_type === "receipt" ? "↓" : item.movement_type === "issue" ? "↑" : "±";
    return `<div class="movement">
      <span class="movement-icon ${item.movement_type}">${icon}</span>
      <span><strong>${item.sku}</strong><small>${item.reference} · ${new Date(item.timestamp).toLocaleDateString()}</small></span>
      <b class="${positive ? "" : "negative"}">${positive ? "+" : ""}${item.quantity}</b>
    </div>`;
  }).join("") : `<p class="empty">No stock movements yet.</p>`;
}

async function loadData() {
  const [inventoryResponse, movementResponse] = await Promise.all([fetch("/inventory"), fetch("/movements?limit=20")]);
  if (!inventoryResponse.ok || !movementResponse.ok) throw new Error("Inventory data is unavailable.");
  const inventory = await inventoryResponse.json();
  const movementData = await movementResponse.json();
  state.items = inventory.items;
  state.movements = movementData.movements;
  document.querySelector("#inventory-value").textContent = money.format(inventory.summary.inventory_value);
  document.querySelector("#units-on-hand").textContent = number.format(inventory.summary.units_on_hand);
  document.querySelector("#product-count").textContent = `Across ${inventory.summary.product_count} products`;
  document.querySelector("#low-count").textContent = inventory.summary.low_stock_count;
  document.querySelector("#out-count").textContent = inventory.summary.out_of_stock_count;
  document.querySelector("#product-select").innerHTML = state.items.map((item) => `<option value="${item.sku}">${item.name} (${item.sku})</option>`).join("");
  renderInventory();
  renderReorders();
  renderMovements();
}

document.querySelector("#search").addEventListener("input", renderInventory);
document.querySelector("#status-filter").addEventListener("change", renderInventory);
document.querySelector("#refresh-button").addEventListener("click", () => loadData().catch(showLoadError));
const dialog = document.querySelector("#movement-dialog");
document.querySelector("#movement-button").addEventListener("click", () => dialog.showModal());
document.querySelector("#close-button").addEventListener("click", () => dialog.close());
dialog.addEventListener("click", (event) => {
  if (event.target === dialog) dialog.close();
});

document.querySelector("#movement-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const data = new FormData(form);
  const type = data.get("movement_type");
  let quantity = Number(data.get("quantity"));
  if (type === "issue") quantity *= -1;
  const payload = {
    sku: data.get("sku"),
    movement_type: type,
    quantity,
    reference: data.get("reference"),
    timestamp: new Date().toISOString(),
  };
  const feedback = document.querySelector("#form-feedback");
  feedback.textContent = "Saving…";
  const response = await fetch("/movements", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const error = await response.json();
    feedback.textContent = error.detail || "Unable to save this movement.";
    return;
  }
  feedback.textContent = "";
  form.reset();
  dialog.close();
  await loadData();
});

function showLoadError(error) {
  document.querySelector("#inventory-table").innerHTML = `<tr><td colspan="5" class="empty">${error.message}</td></tr>`;
}

loadData().catch(showLoadError);
