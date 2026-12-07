const $ = (selector) => document.querySelector(selector);
const messages = {
  de: {
    "page-title": "Ausgaben-Kompass", "app-title": "Ausgaben-Kompass", "privacy-label": "PRIVAT & LOKAL", "language-selector": "Sprache wählen",
    "main-navigation": "Hauptnavigation", "tab-capture": "＋ Erfassen", "tab-analytics": "◔ Auswertung",
    "tab-history": "▤ Verlauf", "tab-categories": "◉ Kategorien", "capture-eyebrow": "BELEG ODER MANUELL",
    "capture-title": "Neue Ausgabe erfassen", "capture-description": "Foto aufnehmen, erkannte Daten prüfen oder die Ausgabe direkt eintragen.",
    "drop-label": "Belegbilder oder PDF-Dateien auswählen oder hier ablegen", "drop-title": "Beleg fotografieren, auswählen oder hier ablegen",
    "file-types": "JPG, PNG, WEBP oder PDF · mehrere Dateien möglich", "drop-hint": "Dateien per Drag & Drop hinzufügen",
    "selected-files": "Ausgewählte Dateien", "analyze-receipt": "Beleg analysieren",
    "ai-hint": "Die KI liest nur Zahlungsempfänger, Leistung, Datum und Endkosten. Die Kategorie wählst du selbst.",
    "review-save": "PRÜFEN & SPEICHERN", "manual-entry": "Manuelle Erfassung", recipient: "Zahlungsempfänger",
    service: "Leistung", date: "Datum", cost: "Kosten (Endkosten in €)", category: "Kategorie",
    "choose-category": "Kategorie auswählen", "new-category": "＋ Neue Kategorie", "confirm-save": "Bestätigen & Speichern",
    cancel: "Abbrechen", "analytics-eyebrow": "AUSGABEN VERSTEHEN", "analytics-title": "Auswertung",
    "analytics-description": "Budgets und Kategorien – mit Prüfung bis in die einzelnen Belege.", period: "Zeitraum",
    "last-x-months": "Letzte X Monate", ytd: "YTD (seit 1. Januar)", "single-month": "Einzelmonat",
    "months-count": "Monate (1–12)", year: "Jahr", month: "Monat", "previous-month": "Vorheriger Monat",
    "next-month": "Nächster Monat", "show-analytics": "Auswertung anzeigen", "total-period": "GESAMTAUSGABEN IM ZEITRAUM",
    overview: "Übersicht", "category-details": "Kategorie-Details", "spending-budget-category": "Ausgaben und Budget pro Kategorie",
    "budget-chart-label": "Budgetbalken nach Kategorie", "category-distribution": "Verteilung nach Kategorie",
    "category-chart-label": "Ausgaben nach Kategorie", "category-summary": "Kategorien-Zusammenfassung",
    "choose-category-label": "Kategorie auswählen", "history-eyebrow": "ALLE EINTRÄGE", "history-title": "Ausgaben-Verlauf",
    "history-description": "Gespeicherte Einträge bearbeiten oder vollständig löschen.", "data-backup": "Datensicherung",
    "data-backup-description": "Lokale SQLite-Datei exportieren oder eine Sicherung importieren.", "export-database": "Datenbank exportieren",
    "import-database": "Datenbank importieren", "history-empty": "Noch keine Ausgaben gespeichert.",
    "categories-eyebrow": "NUR DEINE KATEGORIEN", "categories-title": "Kategorien verwalten",
    "categories-description": "Eigene Farben und optionale Monatsbudgets einrichten.", "category-name": "Kategoriename",
    "color-wheel": "Farbrad", "color-wheel-label": "Interaktives Farbrad", "hex-color": "Hex-Farbe",
    "hex-color-label": "Hex-Farbcode", "monthly-budget": "Monatsbudget (€), optional", "save-category": "Kategorie speichern",
    clear: "Leeren", "save-changes": "Änderungen speichern", footer: "Alle Daten und Belegbilder bleiben auf deinem eigenen Server.",
    "request-failed": "Die Anfrage ist fehlgeschlagen.", uncategorized: "Unkategorisiert", "no-monthly-budget": "Kein Monatsbudget",
    "monthly-budget-value": (amount) => `Monatsbudget ${amount}`, edit: "Bearbeiten", delete: "Löschen",
    "delete-category-confirm": (name) => `Kategorie „${name}“ löschen? Zugeordnete Ausgaben bleiben erhalten.`,
    "uncategorize-confirm": (message) => `${message}\n\nAusgaben dieser Kategorie ausdrücklich auf „Unkategorisiert“ setzen?`,
    "category-deleted": "Kategorie gelöscht.", "invalid-hex": "Bitte einen Hex-Farbcode im Format #RRGGBB eingeben.",
    "category-saved": "Kategorie gespeichert.", "categories-empty": "Noch keine Kategorien. Lege deine erste Kategorie an.",
    "allowed-files": "Erlaubt sind JPG-, PNG-, WEBP- und PDF-Dateien.", "missing-files": "Bitte mindestens eine Bild- oder PDF-Datei auswählen.",
    "processing-files": "Belegdateien werden verarbeitet und analysiert …", "review-extracted": "Erkannte Angaben prüfen",
    "missing-date": "Bitte Datum angeben", "recognition-done": "Erkennung abgeschlossen. Bitte alle Felder und die Kategorie prüfen.",
    "invalid-cost": "Bitte Datum und gültige Endkosten eingeben.", "expense-saved": "Ausgabe gespeichert.",
    "chartjs-missing": "Diagramme benötigen eine Chart.js-Verbindung.",
    "budget-within-label": "Innerhalb Budget / kein Budget", "budget-over-label": "Über Budget", "no-budget": "Kein Budget",
    "budget-total-tooltip": (budget, total) => `Budget: ${budget} · Gesamt: ${total}`,
    "budget-exceeded": (amount) => `Budget überschritten um ${amount}`, remaining: (amount) => `Verbleibend ${amount}`,
    "budget-period-note": (months) => `Budgetvergleich über ${months} ${months === 1 ? "Monat" : "Monate"} (Monatsbudget × Zeitraum).`,
    "total-spending": (amount) => `Gesamtausgaben: ${amount}`, "no-budget-set": "Kein Budget gesetzt",
    "detail-budget-over": (budget, amount) => `Budget ${budget} · überschritten um ${amount}`,
    "detail-budget-left": (budget, amount) => `Budget ${budget} · verbleibend ${amount}`,
    "by-recipient": "Nach Zahlungsempfänger", "by-service": "Nach Leistung", "time-series": "Zeitlicher Verlauf",
    spending: "Ausgaben", "all-category-expenses": "Alle Ausgaben dieser Kategorie",
    "expense-table-headers": ["Datum", "Zahlungsempfänger", "Leistung", "Kosten", "Belegbild", "Aktionen"],
    "receipt-image-alt": (recipient) => `Belegbild ${recipient}`, "no-expenses-period": "In diesem Zeitraum gibt es keine Ausgaben.",
    "edit-expense": "Ausgabe bearbeiten", "delete-expense-confirm": (recipient) => `Ausgabe bei „${recipient}“ vollständig löschen? Zugehöriges Bild wird ebenfalls entfernt.`,
    "expense-deleted": "Ausgabe gelöscht.", "database-export-error": "Datenbankexport fehlgeschlagen.",
    "database-exported": "Datenbank wurde exportiert.", "database-import-confirm": "Die aktuelle Datenbank wird ersetzt; vorher wird ein Backup erstellt. Fortfahren?",
    "database-imported": "Datenbank importiert.", "database-file-name": (date) => `ausgaben-${date}.sqlite3`,
  },
  en: {
    "page-title": "Expense Compass", "app-title": "Expense Compass", "privacy-label": "PRIVATE & LOCAL", "language-selector": "Choose language",
    "main-navigation": "Main navigation", "tab-capture": "＋ Add expense", "tab-analytics": "◔ Analytics",
    "tab-history": "▤ History", "tab-categories": "◉ Categories", "capture-eyebrow": "RECEIPT OR MANUAL",
    "capture-title": "Add an expense", "capture-description": "Take a photo, review the extracted details, or enter an expense directly.",
    "drop-label": "Choose receipt images or PDF files, or drop them here", "drop-title": "Take a receipt photo, choose files, or drop them here",
    "file-types": "JPG, PNG, WEBP or PDF · multiple files supported", "drop-hint": "Drag and drop files here",
    "selected-files": "Selected files", "analyze-receipt": "Analyze receipt",
    "ai-hint": "AI extracts only the recipient, service, date and final cost. You choose the category.",
    "review-save": "REVIEW & SAVE", "manual-entry": "Manual entry", recipient: "Payment recipient",
    service: "Service", date: "Date", cost: "Cost (final amount in €)", category: "Category",
    "choose-category": "Choose a category", "new-category": "＋ New category", "confirm-save": "Confirm & save",
    cancel: "Cancel", "analytics-eyebrow": "UNDERSTAND YOUR SPENDING", "analytics-title": "Analytics",
    "analytics-description": "Budgets and categories, with details down to each expense.", period: "Period",
    "last-x-months": "Last X months", ytd: "YTD (since January 1)", "single-month": "Single month",
    "months-count": "Months (1–12)", year: "Year", month: "Month", "previous-month": "Previous month",
    "next-month": "Next month", "show-analytics": "Show analytics", "total-period": "TOTAL SPENDING IN PERIOD",
    overview: "Overview", "category-details": "Category details", "spending-budget-category": "Spending and budget by category",
    "budget-chart-label": "Budget bars by category", "category-distribution": "Spending by category",
    "category-chart-label": "Spending by category", "category-summary": "Category summary",
    "choose-category-label": "Choose a category", "history-eyebrow": "ALL ENTRIES", "history-title": "Expense history",
    "history-description": "Edit or permanently delete saved expenses.", "data-backup": "Database backup",
    "data-backup-description": "Export the local SQLite database or import a backup.", "export-database": "Export database",
    "import-database": "Import database", "history-empty": "No expenses saved yet.",
    "categories-eyebrow": "YOUR CATEGORIES", "categories-title": "Manage categories",
    "categories-description": "Set custom colors and optional monthly budgets.", "category-name": "Category name",
    "color-wheel": "Color wheel", "color-wheel-label": "Interactive color wheel", "hex-color": "Hex color",
    "hex-color-label": "Hex color code", "monthly-budget": "Monthly budget (€), optional", "save-category": "Save category",
    clear: "Clear", "save-changes": "Save changes", footer: "All data and receipt images stay on your own server.",
    "request-failed": "The request failed.", uncategorized: "Uncategorized", "no-monthly-budget": "No monthly budget",
    "monthly-budget-value": (amount) => `Monthly budget ${amount}`, edit: "Edit", delete: "Delete",
    "delete-category-confirm": (name) => `Delete category “${name}”? Assigned expenses will be kept.`,
    "uncategorize-confirm": (message) => `${message}\n\nExplicitly set this category’s expenses to “Uncategorized”?`,
    "category-deleted": "Category deleted.", "invalid-hex": "Enter a hex color code in the format #RRGGBB.",
    "category-saved": "Category saved.", "categories-empty": "No categories yet. Create your first category.",
    "allowed-files": "Allowed file types are JPG, PNG, WEBP and PDF.", "missing-files": "Choose at least one image or PDF file.",
    "processing-files": "Processing and analyzing receipt files …", "review-extracted": "Review extracted details",
    "missing-date": "Please enter a date", "recognition-done": "Extraction complete. Review all fields and choose a category.",
    "invalid-cost": "Enter a date and a valid final cost.", "expense-saved": "Expense saved.",
    "chartjs-missing": "Charts require a Chart.js connection.", "budget-within-label": "Within budget / no budget", "budget-over-label": "Over budget", "no-budget": "No budget",
    "budget-total-tooltip": (budget, total) => `Budget: ${budget} · Total: ${total}`,
    "budget-exceeded": (amount) => `Over budget by ${amount}`, remaining: (amount) => `${amount} remaining`,
    "budget-period-note": (months) => `Budget comparison over ${months} ${months === 1 ? "month" : "months"} (monthly budget × period).`,
    "total-spending": (amount) => `Total spending: ${amount}`, "no-budget-set": "No budget set",
    "detail-budget-over": (budget, amount) => `Budget ${budget} · over by ${amount}`,
    "detail-budget-left": (budget, amount) => `Budget ${budget} · ${amount} remaining`,
    "by-recipient": "By payment recipient", "by-service": "By service", "time-series": "Spending over time",
    spending: "Spending", "all-category-expenses": "All expenses in this category",
    "expense-table-headers": ["Date", "Payment recipient", "Service", "Cost", "Receipt image", "Actions"],
    "receipt-image-alt": (recipient) => `Receipt image for ${recipient}`, "no-expenses-period": "No expenses in this period.",
    "edit-expense": "Edit expense", "delete-expense-confirm": (recipient) => `Permanently delete the expense at “${recipient}”? Its image will also be removed.`,
    "expense-deleted": "Expense deleted.", "database-export-error": "Database export failed.",
    "database-exported": "Database exported.", "database-import-confirm": "The current database will be replaced after creating a backup. Continue?",
    "database-imported": "Database imported.", "database-file-name": (date) => `expenses-${date}.sqlite3`,
  },
};
let language = localStorage.getItem("receipt-language") === "en" ? "en" : "de";
let euro = new Intl.NumberFormat(language === "de" ? "de-DE" : "en-GB", { style: "currency", currency: "EUR" });
let percent = new Intl.NumberFormat(language === "de" ? "de-DE" : "en-GB", { maximumFractionDigits: 1 });
const state = { categories: [], charts: {}, draftId: null, editingId: null, serviceTouched: false, analytics: null };

function t(key, ...values) {
  const message = messages[language][key];
  return typeof message === "function" ? message(...values) : message ?? key;
}

function applyLanguage() {
  document.documentElement.lang = language;
  document.title = t("page-title");
  document.querySelectorAll("[data-i18n]").forEach((element) => {
    element.textContent = t(element.dataset.i18n);
  });
  document.querySelectorAll("[data-i18n-aria-label]").forEach((element) => {
    element.setAttribute("aria-label", t(element.dataset.i18nAriaLabel));
  });
  document.querySelectorAll(".language-button").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.language === language));
  });
  euro = new Intl.NumberFormat(language === "de" ? "de-DE" : "en-GB", { style: "currency", currency: "EUR" });
  percent = new Intl.NumberFormat(language === "de" ? "de-DE" : "en-GB", { maximumFractionDigits: 1 });
  $("#entry-title").textContent = state.editingId ? t("edit-expense") : state.draftId ? t("review-extracted") : t("manual-entry");
  $("#expense-date").placeholder = state.draftId && !$("#expense-date").value ? t("missing-date") : "";
}

applyLanguage();

document.querySelectorAll(".language-button").forEach((button) => button.addEventListener("click", async () => {
  if (button.dataset.language === language) return;
  language = button.dataset.language;
  localStorage.setItem("receipt-language", language);
  applyLanguage();
  setCategoryOptions($("#category-select"), true, $("#category-select").value);
  setCategoryOptions($("#detail-category"), false, $("#detail-category").value);
  renderCategories();
  if (state.analytics) {
    $("#grand-total").textContent = euro.format(state.analytics.grand_total);
    $("#budget-period-note").textContent = t("budget-period-note", state.analytics.budget_months);
    renderOverview(state.analytics);
  }
  if ($("#detail-category").value) await loadCategoryDetail();
  if (!$("#history-view").classList.contains("hidden")) await loadHistory();
}));

async function api(url, options = {}) {
  const response = await fetch(url, options);
  if (!response.ok) {
    let message = t("request-failed");
    try { message = (await response.json()).detail || message; } catch (_) { /* no JSON body */ }
    throw new Error(message);
  }
  return response.status === 204 ? null : response.json();
}

function showToast(message) {
  const toast = $("#toast");
  toast.textContent = message;
  toast.classList.add("show");
  window.setTimeout(() => toast.classList.remove("show"), 2800);
}

function setStatus(selector, message = "") { $(selector).textContent = message; }
function selectedCategory() { return $("#category-select").value === "null" ? null : Number($("#category-select").value) || null; }

function setCategoryOptions(select, includeBlank = false, selected = "") {
  const placeholder = document.createElement("option");
  placeholder.value = "";
  placeholder.textContent = t("choose-category");
  const uncategorized = document.createElement("option");
  uncategorized.value = "null";
  uncategorized.textContent = t("uncategorized");
  const options = state.categories.map((category) => {
    const option = document.createElement("option");
    option.value = String(category.category_id);
    option.textContent = category.name;
    return option;
  });
  select.replaceChildren(...(includeBlank ? [placeholder, uncategorized, ...options] : [placeholder, ...options]));
  select.value = String(selected ?? "");
}

async function loadCategories() {
  state.categories = await api("/api/categories");
  setCategoryOptions($("#category-select"), true, $("#category-select").value);
  setCategoryOptions($("#detail-category"), false, $("#detail-category").value);
  renderCategories();
}

function resetCategoryForm() {
  $("#category-form").reset();
  $("#category-id").value = "";
  $("#category-color").value = "#557A95";
  $("#category-hex").value = "#557A95";
  $("#save-category").textContent = t("save-category");
  setStatus("#category-status");
  drawColorWheel();
}

function categoryFields(category) {
  $("#category-id").value = category.category_id;
  $("#category-name").value = category.name;
  $("#category-color").value = category.color;
  $("#category-hex").value = category.color;
  $("#category-budget").value = category.monthly_budget ?? "";
  $("#save-category").textContent = t("save-changes");
  drawColorWheel();
  $("#category-form").scrollIntoView({ behavior: "smooth", block: "start" });
}

function renderCategories() {
  const target = $("#categories-list");
  target.replaceChildren();
  if (!state.categories.length) {
    const empty = document.createElement("p");
    empty.className = "empty card";
    empty.textContent = t("categories-empty");
    target.append(empty);
    return;
  }
  state.categories.forEach((category) => {
    const row = document.createElement("article");
    row.className = "card summary-row";
    const info = document.createElement("div");
    info.className = "category-name";
    const dot = document.createElement("span");
    dot.className = "color-dot";
    dot.style.backgroundColor = category.color;
    const label = document.createElement("span");
    label.textContent = category.name;
    const budget = document.createElement("small");
    budget.className = "summary-meta";
    budget.textContent = category.monthly_budget === null ? t("no-monthly-budget") : t("monthly-budget-value", euro.format(category.monthly_budget));
    info.append(dot, label, budget);
    const actions = document.createElement("div");
    actions.className = "category-actions";
    const edit = document.createElement("button");
    edit.type = "button";
    edit.textContent = t("edit");
    edit.addEventListener("click", () => categoryFields(category));
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "danger";
    remove.textContent = t("delete");
    remove.addEventListener("click", async () => {
      if (!window.confirm(t("delete-category-confirm", category.name))) return;
      try {
        try {
          await api(`/api/categories/${category.category_id}`, { method: "DELETE" });
        } catch (error) {
          if (!window.confirm(t("uncategorize-confirm", error.message))) return;
          await api(`/api/categories/${category.category_id}?uncategorize=true`, { method: "DELETE" });
        }
        await loadCategories();
        await loadHistory();
        showToast(t("category-deleted"));
      } catch (error) { setStatus("#category-status", error.message); }
    });
    actions.append(edit, remove);
    row.append(info, actions);
    target.append(row);
  });
}

$("#category-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const color = $("#category-hex").value;
  if (!/^#[0-9a-f]{6}$/i.test(color)) { setStatus("#category-status", t("invalid-hex")); return; }
  const budgetValue = $("#category-budget").value;
  const payload = { name: $("#category-name").value.trim(), color, monthly_budget: budgetValue === "" ? null : Number(budgetValue) };
  const id = $("#category-id").value;
  try {
    await api(id ? `/api/categories/${id}` : "/api/categories", { method: id ? "PUT" : "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    resetCategoryForm();
    await loadCategories();
    showToast(t("category-saved"));
  } catch (error) { setStatus("#category-status", error.message); }
});

$("#reset-category").addEventListener("click", resetCategoryForm);
$("#quick-category").addEventListener("click", () => {
  document.querySelector('[data-view="categories"]').click();
  $("#category-name").focus();
});

function hsvToRgb(hue) {
  const chroma = 1;
  const h = hue / 60;
  const x = chroma * (1 - Math.abs((h % 2) - 1));
  let rgb = h < 1 ? [chroma, x, 0] : h < 2 ? [x, chroma, 0] : h < 3 ? [0, chroma, x] : h < 4 ? [0, x, chroma] : h < 5 ? [x, 0, chroma] : [chroma, 0, x];
  return rgb.map((value) => Math.round(value * 255));
}

function drawColorWheel() {
  const canvas = $("#color-wheel");
  const context = canvas.getContext("2d");
  const { width, height } = canvas;
  const image = context.createImageData(width, height);
  const centerX = width / 2, centerY = height / 2, radius = Math.min(width, height) / 2 - 2;
  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      const dx = x - centerX, dy = y - centerY;
      const offset = (y * width + x) * 4;
      if (Math.hypot(dx, dy) <= radius) {
        const [red, green, blue] = hsvToRgb((Math.atan2(dy, dx) * 180 / Math.PI + 360) % 360);
        image.data[offset] = red; image.data[offset + 1] = green; image.data[offset + 2] = blue; image.data[offset + 3] = 255;
      }
    }
  }
  context.putImageData(image, 0, 0);
  const hex = $("#category-hex").value;
  if (/^#[0-9a-f]{6}$/i.test(hex)) {
    const [red, green, blue] = hex.slice(1).match(/.{2}/g).map((part) => parseInt(part, 16));
    const maximum = Math.max(red, green, blue), minimum = Math.min(red, green, blue);
    const delta = maximum - minimum;
    let hue = delta === 0 ? 0 : maximum === red ? 60 * (((green - blue) / delta) % 6) : maximum === green ? 60 * ((blue - red) / delta + 2) : 60 * ((red - green) / delta + 4);
    if (hue < 0) hue += 360;
    const angle = hue * Math.PI / 180;
    context.beginPath(); context.arc(centerX + Math.cos(angle) * radius * .78, centerY + Math.sin(angle) * radius * .78, 7, 0, Math.PI * 2);
    context.strokeStyle = "#fff"; context.lineWidth = 3; context.stroke();
  }
}

$("#color-wheel").addEventListener("pointerdown", (event) => {
  const canvas = event.currentTarget;
  const rect = canvas.getBoundingClientRect();
  const x = (event.clientX - rect.left) * canvas.width / rect.width;
  const y = (event.clientY - rect.top) * canvas.height / rect.height;
  const pixel = canvas.getContext("2d").getImageData(x, y, 1, 1).data;
  if (!pixel[3]) return;
  const hex = `#${[...pixel.slice(0, 3)].map((value) => value.toString(16).padStart(2, "0")).join("")}`.toUpperCase();
  $("#category-color").value = hex; $("#category-hex").value = hex; drawColorWheel();
});
$("#category-color").addEventListener("input", (event) => { $("#category-hex").value = event.target.value.toUpperCase(); drawColorWheel(); });
$("#category-hex").addEventListener("input", (event) => {
  const value = event.target.value.trim();
  if (/^#[0-9a-f]{6}$/i.test(value)) { $("#category-color").value = value; drawColorWheel(); }
});

document.querySelectorAll(".tab").forEach((tab) => tab.addEventListener("click", async () => {
  document.querySelectorAll(".tab").forEach((button) => button.classList.toggle("active", button === tab));
  document.querySelectorAll(".view").forEach((view) => view.classList.toggle("hidden", view.id !== `${tab.dataset.view}-view`));
  try {
    if (tab.dataset.view === "analytics") await loadAnalytics();
    if (tab.dataset.view === "history") await loadHistory();
    if (tab.dataset.view === "categories") await loadCategories();
  } catch (error) { showToast(error.message); }
}));

document.querySelectorAll(".analytics-subtab").forEach((tab) => tab.addEventListener("click", async () => {
  document.querySelectorAll(".analytics-subtab").forEach((button) => button.classList.toggle("active", button === tab));
  document.querySelectorAll(".analytics-panel").forEach((panel) => panel.classList.toggle("hidden", panel.id !== tab.dataset.panel));
  if (tab.dataset.panel === "detail-panel" && $("#detail-category").value) await loadCategoryDetail();
}));

function setLocalDate(input, value) {
  if (value) { input.value = value; return; }
  const date = new Date();
  input.value = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
}

let recipientTimer;
$("#recipient").addEventListener("input", () => {
  window.clearTimeout(recipientTimer);
  recipientTimer = window.setTimeout(async () => {
    const recipient = $("#recipient").value.trim();
    if (!recipient) return;
    try {
      const suggestion = await api(`/api/service-suggestion?recipient=${encodeURIComponent(recipient)}`);
      if (suggestion.recipient) $("#recipient").value = suggestion.recipient;
      if (suggestion.service && !state.serviceTouched) $("#service").value = suggestion.service;
    } catch (_) { /* suggestions are optional */ }
  }, 250);
});
$("#service").addEventListener("input", () => { state.serviceTouched = true; });

const receiptInput = $("#receipt-file");
const dropZone = $("#drop-zone");

function displaySelectedFiles(files) {
  const list = $("#selected-files-list");
  list.replaceChildren();
  files.forEach((file) => {
    const item = document.createElement("li");
    item.textContent = `${file.name} (${(file.size / 1024 / 1024).toFixed(2)} MB)`;
    list.append(item);
  });
  $("#selected-files").classList.toggle("hidden", files.length === 0);
}

function acceptReceiptFiles(files, fromDrop = false) {
  const selected = Array.from(files);
  const unsupported = selected.some((file) => !/\.(jpe?g|png|webp|pdf)$/i.test(file.name));
  if (unsupported) {
    receiptInput.value = "";
    displaySelectedFiles([]);
    setStatus("#upload-status", t("allowed-files"));
    return;
  }
  if (fromDrop) {
    const transfer = new DataTransfer();
    selected.forEach((file) => transfer.items.add(file));
    receiptInput.files = transfer.files;
  }
  displaySelectedFiles(selected);
  setStatus("#upload-status");
}

receiptInput.addEventListener("change", () => acceptReceiptFiles(receiptInput.files));
dropZone.addEventListener("keydown", (event) => {
  if (event.key === "Enter" || event.key === " ") {
    event.preventDefault();
    receiptInput.click();
  }
});
["dragenter", "dragover"].forEach((eventName) => dropZone.addEventListener(eventName, (event) => {
  event.preventDefault();
  dropZone.classList.add("drag-over");
}));
["dragleave", "drop"].forEach((eventName) => dropZone.addEventListener(eventName, (event) => {
  event.preventDefault();
  dropZone.classList.remove("drag-over");
}));
dropZone.addEventListener("drop", (event) => acceptReceiptFiles(event.dataTransfer.files, true));

$("#upload-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const files = Array.from(receiptInput.files);
  if (!files.length) { setStatus("#upload-status", t("missing-files")); return; }
  setStatus("#upload-status", t("processing-files"));
  const form = new FormData(); files.forEach((file) => form.append("files", file));
  try {
    if (state.draftId) await api(`/api/drafts/${state.draftId}`, { method: "DELETE" });
    const draft = await api("/api/drafts", { method: "POST", body: form });
    state.draftId = draft.draft_id;
    state.editingId = null;
    state.serviceTouched = false;
    $("#draft-id").value = draft.draft_id;
    $("#entry-title").textContent = t("review-extracted");
    $("#recipient").value = draft.recipient;
    $("#service").value = draft.service;
    $("#expense-date").value = draft.date || "";
    $("#expense-date").placeholder = draft.date ? "" : t("missing-date");
    $("#cost").value = draft.cost;
    $("#category-select").value = "";
    setStatus("#upload-status", t("recognition-done"));
    setStatus("#review-status", draft.date ? "" : t("missing-date"));
    $("#expense-form").scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (error) { setStatus("#upload-status", error.message); }
});

$("#expense-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = { recipient: $("#recipient").value.trim(), service: $("#service").value.trim(),
    date: $("#expense-date").value, cost: Number($("#cost").value), category_id: selectedCategory() };
  if (!payload.date || !Number.isFinite(payload.cost)) { setStatus("#review-status", t("invalid-cost")); return; }
  const button = $("#expense-form button[type=submit]"); button.disabled = true;
  try {
    if (state.draftId) await api(`/api/drafts/${state.draftId}/confirm`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    else if (state.editingId) await api(`/api/expenses/${state.editingId}`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    else await api("/api/expenses", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    resetExpenseForm(); showToast(t("expense-saved"));
    if (!$("#history-view").classList.contains("hidden")) await loadHistory();
    if (!$("#analytics-view").classList.contains("hidden")) await loadAnalytics();
  } catch (error) { setStatus("#review-status", error.message); }
  finally { button.disabled = false; }
});

function resetExpenseForm() {
  $("#expense-form").reset();
  $("#entry-title").textContent = t("manual-entry");
  $("#expense-date").placeholder = "";
  $("#draft-id").value = "";
  $("#category-select").value = "";
  state.draftId = null; state.editingId = null; state.serviceTouched = false;
  setLocalDate($("#expense-date"));
  setStatus("#review-status"); setStatus("#upload-status");
  receiptInput.value = "";
  displaySelectedFiles([]);
}

$("#cancel-entry").addEventListener("click", async () => {
  if (state.draftId) { try { await api(`/api/drafts/${state.draftId}`, { method: "DELETE" }); } catch (_) { /* draft may have expired */ } }
  resetExpenseForm();
});

function periodQuery() {
  const type = $("#period-type").value;
  const params = new URLSearchParams({ period: type });
  if (type === "months") params.set("months", String(Math.min(12, Math.max(1, Number($("#months").value) || 1))));
  if (type === "ytd") params.set("year", String(Number($("#selected-year").value) || new Date().getFullYear()));
  if (type === "month") {
    const [year, month] = $("#selected-month").value.split("-");
    if (year && month) { params.set("year", year); params.set("month", month); }
  }
  return params;
}

function updatePeriodControls() {
  const type = $("#period-type").value;
  $("#months-wrap").classList.toggle("hidden", type !== "months");
  $("#year-wrap").classList.toggle("hidden", type !== "ytd");
  $("#month-controls").classList.toggle("hidden", type !== "month");
}
$("#period-type").addEventListener("change", updatePeriodControls);
$("#refresh-analytics").addEventListener("click", loadAnalytics);
$("#months").addEventListener("change", loadAnalytics);
$("#selected-year").addEventListener("change", loadAnalytics);
$("#selected-month").addEventListener("change", loadAnalytics);
$("#previous-month").addEventListener("click", () => moveMonth(-1));
$("#next-month").addEventListener("click", () => moveMonth(1));
function moveMonth(offset) {
  const [year, month] = $("#selected-month").value.split("-").map(Number);
  const moved = new Date(year || new Date().getFullYear(), (month || new Date().getMonth() + 1) - 1 + offset, 1);
  $("#selected-month").value = `${moved.getFullYear()}-${String(moved.getMonth() + 1).padStart(2, "0")}`;
  loadAnalytics();
}

function clearChart(name) { if (state.charts[name]) { state.charts[name].destroy(); delete state.charts[name]; } }
function drawChart(name, config) {
  clearChart(name);
  const canvas = $(`#${name}`);
  if (typeof Chart === "undefined") { canvas.insertAdjacentText("afterend", ` ${t("chartjs-missing")}`); return; }
  state.charts[name] = new Chart(canvas, config);
}

function chartTooltipLabel(context, rows) {
  const row = rows[context.dataIndex];
  return `${row.name}: ${euro.format(row.total)} (${percent.format(row.percentage)} %)`;
}

function renderOverview(data) {
  const rows = data.categories;
  drawChart("budget-chart", {
    type: "bar", data: { labels: rows.map((row) => row.name), datasets: [
      { label: t("budget-within-label"), data: rows.map((row) => row.within_budget), backgroundColor: "#22c55e", stack: "spending" },
      { label: t("budget-over-label"), data: rows.map((row) => row.over_budget), backgroundColor: "#ef4444", stack: "spending" },
    ] },
    options: { indexAxis: "y", responsive: true, scales: { x: { stacked: true, beginAtZero: true, ticks: { callback: (value) => euro.format(value) } }, y: { stacked: true } },
      plugins: { tooltip: { callbacks: { afterBody: (items) => {
        const row = rows[items[0]?.dataIndex];
        if (!row) return "";
        return row.budget_status === "no_budget" ? t("no-budget") : t("budget-total-tooltip", euro.format(row.period_budget), euro.format(row.total));
      } } } } },
  });
  drawChart("category-chart", { type: "doughnut", data: { labels: rows.map((row) => row.name),
    datasets: [{ data: rows.map((row) => Math.max(0, row.total)), backgroundColor: rows.map((row) => row.color), borderColor: "#fff", borderWidth: 2 }] },
    options: { responsive: true, plugins: { legend: { display: false }, tooltip: { callbacks: { label: (context) => chartTooltipLabel(context, rows) } } } } });
  const legend = $("#category-legend"); legend.replaceChildren();
  rows.forEach((row) => {
    const line = document.createElement("div"); line.className = "legend-row";
    const label = document.createElement("span"); label.className = "legend-name";
    const dot = document.createElement("i"); dot.className = "color-dot"; dot.style.background = row.color;
    const name = document.createElement("span"); name.textContent = row.name;
    label.append(dot, name);
    const value = document.createElement("strong"); value.textContent = `${euro.format(row.total)} (${percent.format(row.percentage)} %)`;
    line.append(label, value); legend.append(line);
  });
  const summary = $("#category-summary"); summary.replaceChildren();
  rows.forEach((row) => {
    const line = document.createElement("div"); line.className = "summary-row";
    const link = document.createElement("button"); link.type = "button"; link.className = "category-name";
    const dot = document.createElement("i"); dot.className = "color-dot"; dot.style.background = row.color;
    const name = document.createElement("span"); name.textContent = row.name;
    const meta = document.createElement("small"); meta.className = "summary-meta";
    meta.textContent = row.budget_status === "no_budget" ? t("no-budget") : row.budget_status === "over" ? t("budget-exceeded", euro.format(-row.remaining_budget)) : t("remaining", euro.format(row.remaining_budget));
    link.append(dot, name); link.append(meta);
    link.addEventListener("click", () => {
      if (row.category_id === null) return;
      $("#detail-category").value = String(row.category_id);
      document.querySelector('[data-panel="detail-panel"]').click();
    });
    const total = document.createElement("strong"); total.textContent = euro.format(row.total);
    const status = document.createElement("span"); status.className = `budget-status ${row.budget_status}`; status.textContent = meta.textContent;
    line.append(link, total, status); summary.append(line);
  });
}

async function loadAnalytics() {
  try {
    const params = periodQuery();
    const data = await api(`/api/analytics?${params}`);
    state.analytics = data;
    $("#grand-total").textContent = euro.format(data.grand_total);
    $("#budget-period-note").textContent = t("budget-period-note", data.budget_months);
    renderOverview(data);
    if ($("#detail-category").value) await loadCategoryDetail();
  } catch (error) { showToast(error.message); }
}

$("#detail-category").addEventListener("change", loadCategoryDetail);
async function loadCategoryDetail() {
  const id = $("#detail-category").value;
  if (!id) { $("#category-detail").replaceChildren(); return; }
  try {
    const data = await api(`/api/categories/${id}/analytics?${periodQuery()}`);
    renderCategoryDetail(data);
  } catch (error) { showToast(error.message); }
}

function renderCategoryDetail(data) {
  Object.keys(state.charts).filter((key) => key.startsWith("detail-")).forEach(clearChart);
  const container = $("#category-detail"); container.replaceChildren();
  const head = document.createElement("article"); head.className = "category-detail-head";
  const title = document.createElement("h3"); title.textContent = data.category.name; title.style.color = data.category.color;
  const total = document.createElement("p"); total.textContent = t("total-spending", euro.format(data.total));
  const budget = document.createElement("p"); budget.textContent = data.period_budget === null ? t("no-budget-set") : data.budget_status === "over" ? t("detail-budget-over", euro.format(data.period_budget), euro.format(-data.remaining_budget)) : t("detail-budget-left", euro.format(data.period_budget), euro.format(data.remaining_budget));
  head.append(title, total, budget); container.append(head);
  const charts = document.createElement("div"); charts.className = "detail-charts";
  ["recipients", "services"].forEach((key) => {
    const card = document.createElement("article"); card.className = "card chart-card";
    const heading = document.createElement("h3"); heading.textContent = key === "recipients" ? t("by-recipient") : t("by-service");
    const canvas = document.createElement("canvas"); canvas.id = `detail-${key}-chart`;
    const legend = document.createElement("div"); legend.className = "legend-list";
    const rows = data.breakdowns[key];
    rows.forEach((row, index) => {
      const line = document.createElement("div"); line.className = "legend-row";
      const label = document.createElement("span"); label.className = "legend-name";
      const dot = document.createElement("i"); dot.className = "color-dot";
      const palette = key === "recipients" ? ["#176b53", "#78af89", "#e7ae56", "#6a92bd", "#cf8066", "#9d86bd"] : ["#4d8c75", "#d08b53", "#5c91bd", "#c86969", "#8b7ab8"];
      dot.style.background = palette[index % palette.length];
      const name = document.createElement("span"); name.textContent = row.name;
      label.append(dot, name);
      const amount = document.createElement("strong"); amount.textContent = `${euro.format(row.total)} (${percent.format(row.percentage)} %)`;
      line.append(label, amount); legend.append(line);
    });
    card.append(heading, canvas, legend); charts.append(card);
    if (typeof Chart !== "undefined") state.charts[`detail-${key}-chart`] = new Chart(canvas, {
      type: "doughnut", data: { labels: rows.map((row) => row.name), datasets: [{ data: rows.map((row) => Math.max(0, row.total)), backgroundColor: key === "recipients" ? ["#176b53", "#78af89", "#e7ae56", "#6a92bd", "#cf8066", "#9d86bd"] : ["#4d8c75", "#d08b53", "#5c91bd", "#c86969", "#8b7ab8"], borderColor: "#fff", borderWidth: 2 }] },
      options: { responsive: true, plugins: { legend: { display: false }, tooltip: { callbacks: { label: (context) => chartTooltipLabel(context, rows) } } } },
    });
    else card.append(t("chartjs-missing"));
  });
  if ($("#period-type").value !== "month" && data.monthly.length > 1) {
    const card = document.createElement("article"); card.className = "card chart-card";
    const heading = document.createElement("h3"); heading.textContent = t("time-series");
    const canvas = document.createElement("canvas"); canvas.id = "detail-monthly-chart";
    card.append(heading, canvas); charts.append(card);
    if (typeof Chart !== "undefined") state.charts[canvas.id] = new Chart(canvas, { type: "line", data: { labels: data.monthly.map((row) => row.month), datasets: [{ label: t("spending"), data: data.monthly.map((row) => row.total), borderColor: data.category.color, backgroundColor: `${data.category.color}33`, fill: true, tension: .25 }] }, options: { responsive: true, scales: { y: { ticks: { callback: (value) => euro.format(value) } } } } });
  }
  container.append(charts);
  const tableCard = document.createElement("article"); tableCard.className = "card";
  const tableTitle = document.createElement("h3"); tableTitle.textContent = t("all-category-expenses");
  tableCard.append(tableTitle, makeExpenseTable(data.expenses)); container.append(tableCard);
}

function makeExpenseTable(expenses) {
  const wrapper = document.createElement("div"); wrapper.className = "expense-table-wrap";
  const table = document.createElement("table"); table.className = "expense-table";
  const header = table.createTHead().insertRow();
  t("expense-table-headers").forEach((text) => { const cell = document.createElement("th"); cell.textContent = text; header.append(cell); });
  const body = table.createTBody();
  expenses.forEach((expense) => {
    const row = body.insertRow();
    [expense.date, expense.recipient, expense.service, euro.format(expense.cost)].forEach((text) => { const cell = row.insertCell(); cell.textContent = text; });
    const imageCell = row.insertCell();
    if (expense.image_available) { const image = document.createElement("img"); image.src = `/api/expenses/${expense.expense_id}/image`; image.alt = t("receipt-image-alt", expense.recipient); image.loading = "lazy"; imageCell.append(image); } else imageCell.textContent = "–";
    const actions = row.insertCell(); actions.className = "table-actions";
    const edit = document.createElement("button"); edit.type = "button"; edit.textContent = t("edit"); edit.addEventListener("click", () => editExpense(expense.expense_id));
    const remove = document.createElement("button"); remove.type = "button"; remove.className = "danger"; remove.textContent = t("delete"); remove.addEventListener("click", () => removeExpense(expense.expense_id, expense.recipient));
    actions.append(edit, remove);
  });
  if (!expenses.length) { const row = body.insertRow(); const cell = row.insertCell(); cell.colSpan = 6; cell.textContent = t("no-expenses-period"); }
  wrapper.append(table); return wrapper;
}

async function editExpense(id) {
  try {
    const expense = await api(`/api/expenses/${id}`);
    await loadCategories();
    state.draftId = null; state.editingId = id; state.serviceTouched = true;
    $("#entry-title").textContent = t("edit-expense");
    $("#recipient").value = expense.recipient; $("#service").value = expense.service;
    $("#expense-date").value = expense.date; $("#cost").value = expense.cost;
    $("#category-select").value = expense.category_id === null ? "null" : String(expense.category_id);
    document.querySelector('[data-view="capture"]').click();
    $("#expense-form").scrollIntoView({ behavior: "smooth" });
  } catch (error) { showToast(error.message); }
}

async function removeExpense(id, recipient) {
  if (!window.confirm(t("delete-expense-confirm", recipient))) return;
  try { await api(`/api/expenses/${id}`, { method: "DELETE" }); await loadHistory(); await loadAnalytics(); showToast(t("expense-deleted")); }
  catch (error) { showToast(error.message); }
}

async function loadHistory() {
  const rows = await api("/api/expenses");
  const target = $("#history-list"); target.replaceChildren();
  $("#history-empty").classList.toggle("hidden", rows.length > 0);
  rows.forEach((expense) => {
    const card = document.createElement("article"); card.className = "card history-card";
    const top = document.createElement("div"); top.className = "history-head";
    const info = document.createElement("div"); const title = document.createElement("h3"); title.textContent = expense.recipient;
    const detail = document.createElement("p"); detail.textContent = `${expense.date} · ${expense.service}`;
    const badge = document.createElement("small"); badge.className = "summary-meta";
    const dot = document.createElement("i"); dot.className = "color-dot"; dot.style.display = "inline-block";
    dot.style.background = expense.category_color || "#9CA3AF";
    badge.append(dot, document.createTextNode(` ${expense.category_name || t("uncategorized")}`));
    info.append(title, detail, badge); const cost = document.createElement("strong"); cost.className = "receipt-total"; cost.textContent = euro.format(expense.cost); top.append(info, cost); card.append(top);
    if (expense.image_available) { const image = document.createElement("img"); image.className = "receipt-image"; image.src = `/api/expenses/${expense.expense_id}/image`; image.alt = t("receipt-image-alt", expense.recipient); image.loading = "lazy"; image.style.cssText = "max-width:120px;max-height:150px;object-fit:contain;margin-top:12px;border-radius:8px"; card.append(image); }
    const actions = document.createElement("div"); actions.className = "button-row";
    const edit = document.createElement("button"); edit.type = "button"; edit.className = "secondary"; edit.textContent = t("edit"); edit.addEventListener("click", () => editExpense(expense.expense_id));
    const remove = document.createElement("button"); remove.type = "button"; remove.className = "secondary danger"; remove.textContent = t("delete"); remove.addEventListener("click", () => removeExpense(expense.expense_id, expense.recipient));
    actions.append(edit, remove); card.append(actions); target.append(card);
  });
}

$("#export-database").addEventListener("click", async () => {
  try {
    const response = await fetch("/api/database/export");
    if (!response.ok) throw new Error(t("database-export-error"));
    const link = document.createElement("a"); link.href = URL.createObjectURL(await response.blob());
    link.download = t("database-file-name", new Date().toISOString().slice(0, 10)); link.click(); URL.revokeObjectURL(link.href);
    setStatus("#database-status", t("database-exported"));
  } catch (error) { setStatus("#database-status", error.message); }
});
$("#database-file").addEventListener("change", async (event) => {
  const file = event.target.files[0]; if (!file) return;
  if (!window.confirm(t("database-import-confirm"))) { event.target.value = ""; return; }
  const form = new FormData(); form.append("file", file);
  try { await api("/api/database/import", { method: "POST", body: form }); setStatus("#database-status", t("database-imported")); await loadCategories(); await loadHistory(); await loadAnalytics(); }
  catch (error) { setStatus("#database-status", error.message); }
  finally { event.target.value = ""; }
});

async function initialize() {
  const now = new Date();
  $("#selected-year").value = now.getFullYear();
  $("#selected-month").value = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
  setLocalDate($("#expense-date"));
  setCategoryOptions($("#category-select"), true);
  setCategoryOptions($("#detail-category"));
  drawColorWheel(); updatePeriodControls();
  try { await loadCategories(); } catch (error) { showToast(error.message); }
}

initialize();