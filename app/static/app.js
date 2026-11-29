const categories = JSON.parse(document.getElementById("categories").textContent);
const messages = {
  de: {
    "page-title": "Beleg-Kompass", tagline: "DEIN HAUSHALTSBUDGET", language: "Sprache", "language-selector": "Sprache auswählen",
    "language-de": "Deutsch", "language-en": "Englisch", navigation: "Hauptnavigation",
    "tab-upload": "＋ Beleg erfassen", "tab-analytics": "◔ Auswertung", "tab-history": "▤ Verlauf",
    "upload-eyebrow": "EINKAUF ERFASSEN", "upload-title": "Dein Beleg, ganz einfach.",
    "upload-description": "Wähle ein oder mehrere Bilder oder eine PDF-Datei desselben Belegs aus. Prüfe danach alle erkannten Angaben.",
    "choose-files": "Belegdateien auswählen", "drop-description": "JPG, PNG oder PDF – mehrere Dateien für einen Beleg",
    "drop-hint": "Dateien hierher ziehen und ablegen", "drop-label": "Belegdateien auswählen oder hier ablegen",
    "read-receipt": "Beleg auslesen", "review-eyebrow": "BITTE PRÜFEN", "review-title": "Angaben kontrollieren",
    "manual-entry": "Beleg manuell erfassen", "manual-uploading": "Beleg wird gespeichert …",
    shop: "Geschäft", "shop-hint": "Korrigiere den Namen bei Bedarf. Die Korrektur wird für künftige Belege gelernt.",
    "receipt-date": "Einkaufsdatum", items: "Artikel", "add-item": "＋ Artikel", "item-total": "Summe der Artikel",
    "save-receipt": "Bestätigen & speichern", "discard-draft": "Entwurf verwerfen",
    "analytics-eyebrow": "DEIN ÜBERBLICK", "analytics-title": "Wohin geht dein Geld?",
    "analytics-description": "Deine Ausgaben – übersichtlich nach Zeit, Geschäft und Kategorie.",
    period: "Zeitraum", "last-3-months": "Letzte 3 Monate", "last-6-months": "Letzte 6 Monate",
    "last-12-months": "Letzte 12 Monate", "last-month": "Letzter Monat", "total-spending": "GESAMTAUSGABEN",
    "spending-over-time": "Ausgaben im Zeitverlauf", "monthly-spending": "Monatliche Ausgaben",
    "spending-by-shop": "Ausgaben nach Geschäft", "spending-by-category": "Ausgaben nach Kategorie",
    "history-eyebrow": "DEINE EINKÄUFE", "history-title": "Belegverlauf",
    "history-description": "Alle gespeicherten Belege und ihre Einzelposten.",
    "history-empty": "Noch keine Belege gespeichert.", footer: "Deine Belege bleiben auf deinem eigenen Server.",
    "data-tools-title": "Datenbank", "data-tools-description": "Datenbank sichern oder eine Sicherungsdatei importieren. Beim Import wird die aktuelle Datenbank vorher gesichert.",
    "export-database": "Datenbank exportieren", "import-database-file": "Sicherungsdatei importieren",
    "import-database": "Datenbank importieren", "confirm-import": "Die aktuelle Datenbank wird ersetzt. Vorher wird eine Sicherung erstellt. Fortfahren?",
    "database-exported": "Datenbank wurde exportiert.", "database-imported": "Datenbank wurde importiert. Die vorherige Datenbank wurde gesichert.",
    "database-export-error": "Datenbankexport fehlgeschlagen.", "database-import-error": "Datenbankimport fehlgeschlagen.",
    "manual-saved": (id) => `Beleg #${id} manuell gespeichert.`, "manual-save-error": "Der Beleg konnte nicht gespeichert werden.",
    "no-image": "Kein Belegbild verfügbar",
    "selected-one": "Datei für den Beleg ausgewählt", "selected-many": "Dateien für einen Beleg ausgewählt",
    "uploading": "Belegdateien werden verarbeitet und gemeinsam ausgelesen …",
    "read-error": "Die Anfrage ist fehlgeschlagen.", "item-name": "Artikelname", "price-euro": "Preis in Euro",
    "categories-label": "Kategorie",
    "remove-item": "Artikel entfernen", "missing-total": "Der aufgedruckte Gesamtbetrag wurde nicht erkannt. Bitte prüfe die Summe.",
    "mismatch-total": (calculated, printed, difference) => `Achtung: Summe der Positionen ${calculated}, aufgedruckt ${printed} (Abweichung ${difference}). Bitte kontrollieren.`,
    "receipt-saved": (id) => `Beleg #${id} gespeichert.`, "saved-toast": "Beleg wurde gespeichert.",
    "show-items": "Artikel anzeigen", close: "Schließen", "image-saved": "Bild gespeichert",
    "image-expired": "Bild abgelaufen", "delete-receipt": "Beleg löschen",
    "confirm-delete": (shopName) => `Beleg von ${shopName} wirklich löschen?`,
    "deleted-toast": "Beleg wurde gelöscht.", "shop-image-alt": (shopName) => `Belegbild ${shopName}`,
    "total-chart": "Ausgaben", "delete-error": "Der Beleg konnte nicht gelöscht werden.",
    "drop-skipped": (count) => `${count} Datei(en) übersprungen. Erlaubt sind JPG, PNG und PDF.`,
    "too-many-dropped": "Es können höchstens 10 Dateien pro Beleg ausgewählt werden.",
    categories: {
      "Obst & Gemüse": "Obst & Gemüse", "Milchprodukte & Eier": "Milchprodukte & Eier",
      "Fleisch & Fisch": "Fleisch & Fisch", Backwaren: "Backwaren", Vorratsschrank: "Vorratsschrank",
      "Snacks & Süßigkeiten": "Snacks & Süßigkeiten", Getränke: "Getränke",
      "Haushalt & Reinigung": "Haushalt & Reinigung", Körperpflege: "Körperpflege",
      "Pfand & Rabatte": "Pfand & Rabatte", Sonstiges: "Sonstiges",
    },
  },
  en: {
    "page-title": "Receipt Compass", tagline: "YOUR HOUSEHOLD BUDGET", language: "Language", "language-selector": "Choose language",
    "language-de": "German", "language-en": "English", navigation: "Main navigation",
    "tab-upload": "＋ Add receipt", "tab-analytics": "◔ Analytics", "tab-history": "▤ History",
    "upload-eyebrow": "ADD PURCHASE", "upload-title": "Your receipt, made simple.",
    "upload-description": "Choose one or more images or a PDF of the same receipt. Then review the extracted details.",
    "choose-files": "Choose receipt files", "drop-description": "JPG, PNG or PDF — multiple files for one receipt",
    "drop-hint": "Drag and drop files here", "drop-label": "Choose receipt files or drop them here",
    "read-receipt": "Read receipt", "review-eyebrow": "PLEASE REVIEW", "review-title": "Review details",
    "manual-entry": "Enter receipt manually", "manual-uploading": "Saving receipt …",
    shop: "Shop", "shop-hint": "Correct the name if needed. Your correction will be learned for future receipts.",
    "receipt-date": "Purchase date", items: "Items", "add-item": "＋ Add item", "item-total": "Items total",
    "save-receipt": "Confirm & save", "discard-draft": "Discard draft",
    "analytics-eyebrow": "YOUR OVERVIEW", "analytics-title": "Where does your money go?",
    "analytics-description": "Your spending, broken down by time, shop and category.",
    period: "Period", "last-3-months": "Last 3 months", "last-6-months": "Last 6 months",
    "last-12-months": "Last 12 months", "last-month": "Last month", "total-spending": "TOTAL SPENDING",
    "spending-over-time": "Spending over time", "monthly-spending": "Monthly spending",
    "spending-by-shop": "Spending by shop", "spending-by-category": "Spending by category",
    "history-eyebrow": "YOUR PURCHASES", "history-title": "Receipt history",
    "history-description": "All saved receipts and their line items.",
    "history-empty": "No receipts saved yet.", footer: "Your receipts stay on your own server.",
    "data-tools-title": "Database", "data-tools-description": "Export a database backup or import one. The current database is backed up before importing.",
    "export-database": "Export database", "import-database-file": "Choose a database backup",
    "import-database": "Import database", "confirm-import": "This replaces the current database. A backup will be created first. Continue?",
    "database-exported": "Database exported.", "database-imported": "Database imported. The previous database was backed up.",
    "database-export-error": "Database export failed.", "database-import-error": "Database import failed.",
    "manual-saved": (id) => `Receipt #${id} saved manually.`, "manual-save-error": "Could not save the receipt.",
    "no-image": "No receipt image available",
    "selected-one": "file selected for this receipt", "selected-many": "files selected for one receipt",
    "uploading": "Processing and reading receipt files together …",
    "read-error": "The request failed.", "item-name": "Item name", "price-euro": "Price in euros",
    "categories-label": "Category",
    "remove-item": "Remove item", "missing-total": "The printed total was not recognized. Please check the sum.",
    "mismatch-total": (calculated, printed, difference) => `Warning: line items total ${calculated}, printed total ${printed} (difference ${difference}). Please review.`,
    "receipt-saved": (id) => `Receipt #${id} saved.`, "saved-toast": "Receipt saved.",
    "show-items": "Show items", close: "Close", "image-saved": "Image saved",
    "image-expired": "Image expired", "delete-receipt": "Delete receipt",
    "confirm-delete": (shopName) => `Delete the receipt from ${shopName}?`,
    "deleted-toast": "Receipt deleted.", "shop-image-alt": (shopName) => `Receipt image for ${shopName}`,
    "total-chart": "Spending", "delete-error": "Could not delete the receipt.",
    "drop-skipped": (count) => `${count} file(s) skipped. Only JPG, PNG and PDF are supported.`,
    "too-many-dropped": "You can select at most 10 files per receipt.",
    categories: {
      "Obst & Gemüse": "Produce", "Milchprodukte & Eier": "Dairy & Eggs",
      "Fleisch & Fisch": "Meat & Fish", Backwaren: "Bakery", Vorratsschrank: "Pantry",
      "Snacks & Süßigkeiten": "Snacks & Sweets", Getränke: "Beverages",
      "Haushalt & Reinigung": "Household & Cleaning", Körperpflege: "Personal Care",
      "Pfand & Rabatte": "Deposits & Discounts", Sonstiges: "Other",
    },
  },
};
let language = localStorage.getItem("receipt-language") === "en" ? "en" : "de";
let euro = new Intl.NumberFormat("de-DE", { style: "currency", currency: "EUR" });
let monthFormat = new Intl.DateTimeFormat("de-DE", { month: "short", year: "2-digit" });
let currentDraftId = null;
let currentDraftData = null;
let manualEntryMode = false;
let charts = {};
let selectedPreviewUrls = [];
let historyReceipts = [];

function t(key, ...args) {
  const message = messages[language][key];
  return typeof message === "function" ? message(...args) : (message || key);
}

function categoryName(category) {
  return messages[language].categories[category] || category;
}

function applyLanguage() {
  document.documentElement.lang = language;
  document.querySelectorAll(".language-button").forEach((button) => {
    const selected = button.dataset.language === language;
    button.setAttribute("aria-pressed", String(selected));
    button.setAttribute("aria-label", t(`language-${button.dataset.language}`));
    button.title = t(`language-${button.dataset.language}`);
  });
  euro = new Intl.NumberFormat(language === "de" ? "de-DE" : "en-GB", { style: "currency", currency: "EUR" });
  monthFormat = new Intl.DateTimeFormat(language === "de" ? "de-DE" : "en-GB", { month: "short", year: "2-digit" });
  document.querySelectorAll("[data-i18n]").forEach((element) => {
    element.textContent = t(element.dataset.i18n);
  });
  document.querySelectorAll("[data-i18n-aria-label]").forEach((element) => {
    element.setAttribute("aria-label", t(element.dataset.i18nAriaLabel));
  });
  document.querySelectorAll(".item-row").forEach((row) => {
    const select = row.querySelector("select");
    const selected = select.value;
    [...select.options].forEach((option) => {
      option.textContent = categoryName(option.value);
    });
    select.setAttribute("aria-label", t("categories-label"));
    row.querySelector(".item-name").placeholder = t("item-name");
    row.querySelector(".item-name").setAttribute("aria-label", t("item-name"));
    row.querySelector('input[type="number"]').setAttribute("aria-label", t("price-euro"));
    row.querySelector(".remove-item").setAttribute("aria-label", t("remove-item"));
    select.value = selected;
  });
  updateSelectedFiles();
  updateSum();
  if (currentDraftData) showMismatchWarning(currentDraftData);
  document.querySelectorAll("[data-error-original]").forEach((element) => {
    element.textContent = translatedError(element.dataset.errorOriginal);
  });
  document.querySelectorAll("[data-message-key]").forEach((element) => {
    const args = JSON.parse(element.dataset.messageArgs || "[]");
    element.textContent = t(element.dataset.messageKey, ...args);
  });
  const toast = document.getElementById("toast");
  if (toast.classList.contains("show")) {
    if (toast.dataset.messageKey) {
      toast.textContent = t(toast.dataset.messageKey, ...JSON.parse(toast.dataset.messageArgs || "[]"));
    } else if (toast.dataset.errorOriginal) {
      toast.textContent = translatedError(toast.dataset.errorOriginal);
    }
  }
  if (historyReceipts.length) {
    document.getElementById("history-list").replaceChildren(...historyReceipts.map(renderReceipt));
  }
  const activeView = document.querySelector(".tab.active")?.dataset.view;
  if (activeView === "analytics") loadAnalytics();
}

function updateSelectedFiles() {
  const input = document.getElementById("receipt-file");
  const container = document.getElementById("selected-files");
  const list = document.getElementById("selected-files-list");
  const files = [...input.files];
  selectedPreviewUrls.forEach((url) => URL.revokeObjectURL(url));
  selectedPreviewUrls = [];
  list.replaceChildren();
  container.classList.toggle("hidden", files.length === 0);
  if (!files.length) return;

  document.getElementById("selected-files-count").textContent =
    `${files.length} ${t(files.length === 1 ? "selected-one" : "selected-many")}`;
  files.forEach((file) => {
    const entry = document.createElement("div");
    entry.className = "selected-file";
    let preview;
    if (file.type === "application/pdf" || file.name.toLowerCase().endsWith(".pdf")) {
      preview = document.createElement("span");
      preview.className = "selected-file-icon";
      preview.textContent = "PDF";
    } else {
      preview = document.createElement("img");
      const url = URL.createObjectURL(file);
      selectedPreviewUrls.push(url);
      preview.src = url;
      preview.alt = "";
    }
    const name = document.createElement("span");
    name.textContent = file.name;
    entry.append(preview, name);
    list.append(entry);
  });
}

function showToast(message) {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.classList.add("show");
  window.setTimeout(() => toast.classList.remove("show"), 2600);
}

function setTranslatedMessage(element, key, ...args) {
  element.dataset.messageKey = key;
  element.dataset.messageArgs = JSON.stringify(args);
  delete element.dataset.errorOriginal;
  element.textContent = t(key, ...args);
}

function setErrorMessage(element, message) {
  element.dataset.errorOriginal = message;
  delete element.dataset.messageKey;
  delete element.dataset.messageArgs;
  element.textContent = translatedError(message);
}

function setPlainMessage(element, message = "") {
  delete element.dataset.errorOriginal;
  delete element.dataset.messageKey;
  delete element.dataset.messageArgs;
  element.textContent = message;
}

function showTranslatedToast(key, ...args) {
  const toast = document.getElementById("toast");
  toast.dataset.messageKey = key;
  toast.dataset.messageArgs = JSON.stringify(args);
  delete toast.dataset.errorOriginal;
  showToast(t(key, ...args));
}

function showErrorToast(message) {
  const toast = document.getElementById("toast");
  toast.dataset.errorOriginal = message;
  delete toast.dataset.messageKey;
  delete toast.dataset.messageArgs;
  showToast(translatedError(message));
}

function translatedError(message) {
  if (language === "de") return message;
  const known = {
    "Die Anfrage ist fehlgeschlagen.": "The request failed.",
    "Bitte mindestens eine Belegdatei auswählen.": "Please choose at least one receipt file.",
    "Es können höchstens 10 Dateien pro Beleg hochgeladen werden.": "You can upload at most 10 files per receipt.",
    "Erlaubt sind JPG-, PNG- und PDF-Dateien.": "Only JPG, PNG and PDF files are supported.",
    "Dateiendung und Dateityp stimmen nicht überein.": "The file extension and file type do not match.",
    "Die Belegdateien sind zusammen zu groß.": "The receipt files exceed the combined upload size limit.",
    "Eine Belegdatei ist leer.": "One of the selected files is empty.",
    "Mindestens eine Datei ist kein lesbares Bild oder PDF.": "At least one file is not a readable image or PDF.",
    "Die PDF-Datei konnte nicht gelesen werden.": "The PDF file could not be read.",
    "Die PDF-Datei ist leer oder passwortgeschützt.": "The PDF is empty or password-protected.",
    "Ein Beleg darf höchstens 10 Seiten enthalten.": "A receipt can contain at most 10 pages.",
    "GEMINI_API_KEY ist auf dem Server nicht konfiguriert.": "GEMINI_API_KEY is not configured on the server.",
    "Der Entwurf ist abgelaufen oder wurde abgebrochen.": "The draft has expired or was cancelled.",
    "Bitte eine SQLite-Datenbankdatei auswählen.": "Please choose a SQLite database file.",
    "Die Datenbankdatei ist größer als 100 MB.": "The database file is larger than 100 MB.",
    "Die Datenbankdatei ist leer.": "The database file is empty.",
    "Die Datenbankdatei ist beschädigt.": "The database file is corrupted.",
    "Die Datei enthält keine Beleg-Kompass-Datenbank.": "The file is not a Receipt Compass database.",
    "Die Datei enthält keine unterstützte Beleg-Kompass-Datenbank.": "The file does not contain a supported Receipt Compass database.",
    "Die Datenbank enthält ungültige Artikelverknüpfungen.": "The database contains invalid item references.",
    "Die Datenbank konnte nicht importiert werden.": "The database could not be imported.",
  };
  return known[message] || message;
}

function startManualEntry() {
  manualEntryMode = true;
  currentDraftId = null;
  currentDraftData = null;
  document.getElementById("upload-form").classList.add("hidden");
  document.getElementById("review-form").reset();
  document.getElementById("shop").value = "";
  const now = new Date();
  const localDate = new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
  document.getElementById("receipt-date").value = localDate;
  document.getElementById("items-list").replaceChildren();
  addItem({ item_name: "", price: "", category: "Sonstiges" });
  updateSum();
  document.getElementById("mismatch-warning").classList.add("hidden");
  setPlainMessage(document.getElementById("review-status"));
  document.getElementById("review-panel").classList.remove("hidden");
  document.getElementById("review-panel").scrollIntoView({ behavior: "smooth" });
}

async function request(url, options = {}) {
  const response = await fetch(url, options);
  if (!response.ok) {
    let message = "Die Anfrage ist fehlgeschlagen.";
    try {
      const body = await response.json();
      message = body.detail || message;
    } catch (_) {
      // Keep the generic error when the server does not return JSON.
    }
    throw new Error(message);
  }
  return response.status === 204 ? null : response.json();
}

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((button) => button.classList.remove("active"));
    document.querySelectorAll(".view").forEach((view) => {
      view.classList.remove("active");
      view.classList.add("hidden");
    });
    tab.classList.add("active");
    const view = document.getElementById(`${tab.dataset.view}-view`);
    view.classList.add("active");
    view.classList.remove("hidden");
    if (tab.dataset.view === "history") loadHistory();
    if (tab.dataset.view === "analytics") loadAnalytics();
  });
});

function addItem(item = { item_name: "", price: 0, category: "Sonstiges" }) {
  const row = document.createElement("div");
  row.className = "item-row";
  const name = document.createElement("input");
  name.className = "item-name";
  name.placeholder = t("item-name");
  name.maxLength = 200;
  name.required = true;
  name.value = item.item_name || "";
  name.setAttribute("aria-label", t("item-name"));
  const price = document.createElement("input");
  price.type = "number";
  price.step = "0.01";
  price.required = true;
  price.inputMode = "decimal";
  price.value = item.price ?? 0;
  price.setAttribute("aria-label", t("price-euro"));
  const category = document.createElement("select");
  category.setAttribute("aria-label", t("categories-label"));
  categories.forEach((value) => {
    const option = document.createElement("option");
    option.value = value;
    option.textContent = categoryName(value);
    option.selected = value === item.category;
    category.append(option);
  });
  const remove = document.createElement("button");
  remove.type = "button";
  remove.className = "remove-item";
  remove.textContent = "×";
  remove.setAttribute("aria-label", t("remove-item"));
  remove.addEventListener("click", () => {
    row.remove();
    updateSum();
  });
  row.append(name, price, category, remove);
  document.getElementById("items-list").append(row);
  price.addEventListener("input", updateSum);
  return row;
}

function updateSum() {
  const total = [...document.querySelectorAll(".item-row input[type=number]")]
    .reduce((sum, input) => sum + (Number.parseFloat(input.value) || 0), 0);
  document.getElementById("calculated-total").textContent = euro.format(total);
}

function showMismatchWarning(draft) {
  const warning = document.getElementById("mismatch-warning");
  if (!draft.total_mismatch) {
    warning.classList.add("hidden");
    return;
  }
  warning.textContent = draft.printed_total === null
    ? t("missing-total")
    : t("mismatch-total", euro.format(draft.calculated_total), euro.format(draft.printed_total), euro.format(draft.discrepancy));
  warning.classList.remove("hidden");
}

document.getElementById("upload-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const fileInput = document.getElementById("receipt-file");
  const status = document.getElementById("upload-status");
  if (!fileInput.files.length) return;
  setTranslatedMessage(status, "uploading");
  const data = new FormData();
  [...fileInput.files].forEach((file) => data.append("files", file));
  try {
    const draft = await request("/api/drafts", { method: "POST", body: data });
    currentDraftId = draft.draft_id;
    currentDraftData = draft;
    document.getElementById("draft-id").value = draft.draft_id;
    document.getElementById("shop").value = draft.shop;
    const dateInput = document.getElementById("receipt-date");
    dateInput.value = draft.receipt_date || "";
    dateInput.setAttribute("aria-invalid", draft.receipt_date ? "false" : "true");
    document.getElementById("items-list").replaceChildren();
    draft.items.forEach((item) => addItem(item));
    if (!draft.items.length) addItem();
    updateSum();
    showMismatchWarning(draft);
    document.getElementById("review-panel").classList.remove("hidden");
    setPlainMessage(status);
    document.getElementById("review-panel").scrollIntoView({ behavior: "smooth" });
  } catch (error) {
    setErrorMessage(status, error.message);
  }
});

document.getElementById("manual-entry").addEventListener("click", async () => {
  if (currentDraftId) {
    try {
      await request(`/api/drafts/${currentDraftId}`, { method: "DELETE" });
    } catch (error) {
      showErrorToast(error.message);
      return;
    }
  }
  startManualEntry();
});

const receiptInput = document.getElementById("receipt-file");
const dropZone = document.getElementById("drop-zone");
receiptInput.addEventListener("change", updateSelectedFiles);
dropZone.addEventListener("keydown", (event) => {
  if (event.key === "Enter" || event.key === " ") {
    event.preventDefault();
    receiptInput.click();
  }
});
["dragenter", "dragover"].forEach((eventName) => {
  dropZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    event.stopPropagation();
    dropZone.classList.add("drag-over");
  });
});
["dragleave", "drop"].forEach((eventName) => {
  dropZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    event.stopPropagation();
    if (eventName === "drop" || !dropZone.contains(event.relatedTarget)) {
      dropZone.classList.remove("drag-over");
    }
    if (eventName !== "drop") return;
    const dropped = [...event.dataTransfer.files];
    const allowed = dropped.filter((file) => /\.(jpe?g|png|pdf)$/i.test(file.name));
    const remaining = dropped.length - allowed.length;
    const transfer = new DataTransfer();
    const combined = [...receiptInput.files, ...allowed];
    combined.slice(0, 10).forEach((file) => transfer.items.add(file));
    receiptInput.files = transfer.files;
    const rejectedCount = remaining + Math.max(0, combined.length - 10);
    const uploadStatus = document.getElementById("upload-status");
    if (rejectedCount && combined.length > 10) {
      setTranslatedMessage(uploadStatus, "too-many-dropped");
    } else if (rejectedCount) {
      setTranslatedMessage(uploadStatus, "drop-skipped", rejectedCount);
    } else {
      setPlainMessage(uploadStatus);
    }
    updateSelectedFiles();
  });
});
document.querySelectorAll(".language-button").forEach((button) => {
  button.addEventListener("click", () => {
    language = button.dataset.language === "en" ? "en" : "de";
    localStorage.setItem("receipt-language", language);
    applyLanguage();
  });
});
applyLanguage();
loadShopSuggestions();
document.getElementById("add-item").addEventListener("click", () => addItem());
document.getElementById("receipt-date").addEventListener("input", (event) => {
  event.target.setAttribute("aria-invalid", event.target.value ? "false" : "true");
});
document.getElementById("cancel-draft").addEventListener("click", async () => {
  if (currentDraftId) {
    try {
      await request(`/api/drafts/${currentDraftId}`, { method: "DELETE" });
    } catch (error) {
      showErrorToast(error.message);
    }
  }
  currentDraftId = null;
  currentDraftData = null;
  manualEntryMode = false;
  document.getElementById("review-panel").classList.add("hidden");
  document.getElementById("upload-form").classList.remove("hidden");
  document.getElementById("upload-form").reset();
  updateSelectedFiles();
});

document.getElementById("review-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const status = document.getElementById("review-status");
  if (!currentDraftId && !manualEntryMode) return;
  const rows = [...document.querySelectorAll(".item-row")];
  const payload = {
    shop: document.getElementById("shop").value,
    receipt_date: document.getElementById("receipt-date").value,
    items: rows.map((row) => ({
      item_name: row.querySelector(".item-name").value,
      price: Number(row.querySelector('input[type="number"]').value),
      category: row.querySelector("select").value,
    })),
  };
  try {
    const saved = await request(
      currentDraftId ? `/api/drafts/${currentDraftId}/confirm` : "/api/receipts/manual",
      {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      },
    );
    setTranslatedMessage(status, manualEntryMode ? "manual-saved" : "receipt-saved", saved.receipt_id);
    currentDraftId = null;
    currentDraftData = null;
    manualEntryMode = false;
    document.getElementById("review-panel").classList.add("hidden");
    document.getElementById("upload-form").classList.remove("hidden");
    document.getElementById("upload-form").reset();
    updateSelectedFiles();
    loadShopSuggestions();
    showTranslatedToast("saved-toast");
  } catch (error) {
    setErrorMessage(status, error.message);
  }
});

document.getElementById("export-database").addEventListener("click", async () => {
  const status = document.getElementById("database-status");
  try {
    const response = await fetch("/api/database/export");
    if (!response.ok) {
      let message = "Die Datenbank konnte nicht exportiert werden.";
      try {
        message = (await response.json()).detail || message;
      } catch (_) {
        // Keep the generic error when the server does not return JSON.
      }
      throw new Error(message);
    }
    const url = URL.createObjectURL(await response.blob());
    const link = document.createElement("a");
    link.href = url;
    link.download = `receipt-kompass-${new Date().toISOString().slice(0, 10)}.sqlite3`;
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    setTranslatedMessage(status, "database-exported");
  } catch (error) {
    setErrorMessage(status, error.message);
  }
});

document.getElementById("import-database-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!window.confirm(t("confirm-import"))) return;
  const form = event.currentTarget;
  const status = document.getElementById("database-status");
  const file = document.getElementById("database-file").files[0];
  if (!file) return;
  const data = new FormData();
  data.append("file", file);
  try {
    await request("/api/database/import", { method: "POST", body: data });
    setTranslatedMessage(status, "database-imported");
    form.reset();
    currentDraftId = null;
    currentDraftData = null;
    manualEntryMode = false;
    document.getElementById("review-panel").classList.add("hidden");
    document.getElementById("upload-form").classList.remove("hidden");
    loadShopSuggestions();
    if (document.querySelector(".tab.active")?.dataset.view === "history") loadHistory();
    if (document.querySelector(".tab.active")?.dataset.view === "analytics") loadAnalytics();
  } catch (error) {
    setErrorMessage(status, error.message);
  }
});

function renderTable(target, rows) {
  const table = document.createElement("table");
  table.className = "breakdown";
  rows.forEach((row) => {
    const line = table.insertRow();
    line.insertCell().textContent = categoryName(row.name);
    line.insertCell().textContent = euro.format(row.total);
  });
  document.getElementById(target).replaceChildren(table);
}

function drawChart(id, config) {
  if (charts[id]) charts[id].destroy();
  if (typeof Chart === "undefined") return false;
  charts[id] = new Chart(document.getElementById(id), config);
  return true;
}

document.getElementById("months").addEventListener("change", loadAnalytics);
async function loadAnalytics() {
  try {
    const data = await request(`/api/analytics?months=${document.getElementById("months").value}`);
    document.getElementById("grand-total").textContent = euro.format(data.grand_total);
    const monthlyLabels = data.monthly.map((entry) => {
      const [year, month] = entry.month.split("-").map(Number);
      return monthFormat.format(new Date(year, month - 1, 1));
    });
    drawChart("monthly-chart", {
      type: "bar",
      data: { labels: monthlyLabels, datasets: [{ label: t("total-chart"), data: data.monthly.map((entry) => entry.total), backgroundColor: "#71b28d", borderRadius: 7 }] },
      options: { responsive: true, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { callback: (value) => `${value} €` } } } },
    });
    const palette = ["#176b53", "#78af89", "#e7ae56", "#6a92bd", "#cf8066", "#9d86bd", "#5cabb1", "#a9b969", "#d084a5", "#9babb0"];
    for (const [id, key, target] of [["shop-chart", "shops", "shop-table"], ["category-chart", "categories", "category-table"]]) {
      const rows = data[key];
      drawChart(id, {
        type: "doughnut",
        data: { labels: rows.map((row) => categoryName(row.name)), datasets: [{ data: rows.map((row) => row.total), backgroundColor: rows.map((_, index) => palette[index % palette.length]), borderWidth: 2, borderColor: "#fff" }] },
        options: { responsive: true, plugins: { legend: { position: "bottom" } } },
      });
      renderTable(target, rows);
    }
  } catch (error) {
    showErrorToast(error.message);
  }
}

function renderReceipt(receipt) {
  const card = document.createElement("article");
  card.className = "receipt-card";
  const head = document.createElement("div");
  head.className = "receipt-head";
  const title = document.createElement("div");
  const heading = document.createElement("h3");
  heading.textContent = receipt.shop;
  const date = document.createElement("p");
  date.textContent = new Date(`${receipt.receipt_date}T12:00:00`).toLocaleDateString(language === "de" ? "de-DE" : "en-GB");
  title.append(heading, date);
  const total = document.createElement("span");
  total.className = "receipt-total";
  total.textContent = euro.format(receipt.total);
  head.append(title, total);
  card.append(head);
  const actions = document.createElement("div");
  actions.className = "receipt-actions";
  const details = document.createElement("button");
  details.textContent = t("show-items");
  actions.append(details);
  let expanded = false;
  details.addEventListener("click", async () => {
    if (expanded) {
      card.querySelector(".receipt-items")?.remove();
      card.querySelector(".receipt-image")?.remove();
      expanded = false;
      details.textContent = t("show-items");
      return;
    }
    try {
      const result = await request(`/api/receipts/${receipt.receipt_id}`);
      const list = document.createElement("ul");
      list.className = "receipt-items";
      result.items.forEach((item) => {
        const line = document.createElement("li");
        const itemName = document.createElement("span");
        itemName.textContent = `${item.item_name} · ${categoryName(item.category)}`;
        const itemPrice = document.createElement("strong");
        itemPrice.textContent = euro.format(item.price);
        line.append(itemName, itemPrice);
        list.append(line);
      });
      card.append(list);
      if (receipt.image_available) {
        const image = document.createElement("img");
        image.className = "receipt-image";
        image.src = `/api/receipts/${receipt.receipt_id}/image`;
        image.alt = t("shop-image-alt", receipt.shop);
        card.append(image);
      }
      expanded = true;
      details.textContent = t("close");
    } catch (error) {
      showErrorToast(error.message);
    }
  });
  if (receipt.image_available) {
    const imageLink = document.createElement("span");
    imageLink.textContent = t("image-saved");
    actions.append(imageLink);
  } else {
    const expired = document.createElement("span");
    expired.textContent = t("no-image");
    actions.append(expired);
  }
  const remove = document.createElement("button");
  remove.className = "delete-button";
  remove.textContent = t("delete-receipt");
  remove.addEventListener("click", async () => {
    if (!window.confirm(t("confirm-delete", receipt.shop))) return;
    try {
      await request(`/api/receipts/${receipt.receipt_id}`, { method: "DELETE" });
      card.remove();
      historyReceipts = historyReceipts.filter((entry) => entry.receipt_id !== receipt.receipt_id);
      document.getElementById("history-empty").classList.toggle("hidden", historyReceipts.length > 0);
      showTranslatedToast("deleted-toast");
    } catch (error) {
      showErrorToast(error.message);
    }
  });
  actions.append(remove);
  card.append(actions);
  return card;
}

async function loadHistory() {
  const target = document.getElementById("history-list");
  try {
    historyReceipts = await request("/api/receipts");
    target.replaceChildren(...historyReceipts.map(renderReceipt));
    document.getElementById("history-empty").classList.toggle("hidden", historyReceipts.length > 0);
  } catch (error) {
    showErrorToast(error.message);
  }
}

async function loadShopSuggestions() {
  try {
    const shops = await request("/api/shops");
    const list = document.getElementById("shop-suggestions");
    list.replaceChildren(...shops.map((shop) => {
      const option = document.createElement("option");
      option.value = shop;
      return option;
    }));
  } catch (error) {
    showErrorToast(error.message);
  }
}
