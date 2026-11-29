# Project Specification: Self-Hosted Grocery Receipt Tracker (Raspberry Pi Web App)

Build a complete, production-ready, mobile-first **web application** designed to be hosted on a Raspberry Pi 5 (64-bit Linux) and developed/tested on a Windows PC. Users open the web app in their phone's browser to photograph or upload grocery receipts, review and correct AI-extracted items, save them to a local SQLite database, and view interactive spending analytics rendered on the phone.

---

## 1. Tech Stack & Cross-Platform Requirements
- **Backend:** Python 3.11+ with **FastAPI** and **Uvicorn**.
- **AI Integration:** Official **`google-genai`** Python SDK (do NOT use the deprecated `google-generativeai` package). Default to a Gemini API Free Tier multimodal model (e.g., `gemini-3.8-flash` or `gemini-3.5-flash-lite`), configurable via an environment variable (`GEMINI_MODEL`) so it can be updated without code changes. Use Gemini **Structured Outputs** (Pydantic response schema + `application/json`) for deterministic JSON parsing.
- **Image Processing:** `Pillow` (resize and compress images in memory/disk).
- **Database:** Built-in Python `sqlite3` (no external DB server required). Use SQLite's native `.backup()` API in Python so backups work identically on Windows and Linux without shelling out to CLI tools.
- **Frontend:** Mobile-first web app served directly by FastAPI (HTML5, responsive CSS, vanilla JS or lightweight Alpine.js/HTMX) with **Chart.js** (or **ECharts**) for client-side interactive charts. Use `<input type="file" accept="image/*" capture="environment">` so mobile browsers open the camera directly. Do **not** build a native iOS/Android app.
- **Cross-Platform Rule (Windows + Raspberry Pi):** Use `pathlib.Path` everywhere, always specify `encoding="utf-8"`, avoid OS-specific shell commands in Python code, and ensure all dependencies have clean wheels for both Windows (x86_64) and Raspberry Pi OS (Linux ARM64).

---

## 2. Core Application Workflows

### A. Receipt Upload, Processing & Verification Flow
1. **Upload:** The user snaps or selects a receipt photo in the mobile web UI and submits it to the backend.
2. **Resize & Compress:** The backend automatically fixes EXIF orientation, resizes the image (e.g., max 1600px on the longest side), and compresses it as a JPEG (e.g., quality ~80) before sending it to the Gemini API.
3. **AI Extraction (Gemini API Free Tier):** Send the compressed image to Gemini with a strict structured JSON schema requesting:
   - `shop_raw`: Raw store name printed on the receipt.
   - `receipt_date`: Purchase date printed on the receipt (`YYYY-MM-DD`), or `null` if unreadable/missing.
   - `printed_total`: Final total printed on the receipt **after** all negative items (discounts, coupons, bottle deposits/Pfand returns) are applied.
   - `items`: List of line items, each containing:
     - `item_name` (string)
     - `price` (float; **must allow negative values** for discounts, *Pfand* returns, coupons, etc.)
     - `category` (strictly constrained to a **pre-defined category list** configurable in one central config file, e.g., `Produce`, `Dairy & Eggs`, `Meat & Fish`, `Bakery`, `Pantry`, `Snacks & Sweets`, `Beverages`, `Household & Cleaning`, `Personal Care`, `Pfand & Discounts`, `Other`).
4. **Shop Normalization:** Normalize recognized shop names via a configurable mapping/rule module (e.g., `"REWE Markt GmbH"`, `"REWE City"`, `"REWE"` -> `"REWE"`; similarly for `ALDI`, `LIDL`, `EDEKA`, `DM`, `ROSSMANN`, `KAUFLAND`, `PENNY`, `NETTO`, etc., with a clean fallback for unknown shops).
5. **Automatic Total Sanity Check & Flagging:** Calculate `calculated_total = round(sum(item.price), 2)` and compare it against `printed_total`. If they differ by more than `0.01` (or if `printed_total` is missing), attach a prominent `total_mismatch` warning flag with the exact discrepancy.
6. **Mandatory User Verification Screen (Before Final DB Save):**
   - Return the parsed draft (normalized shop, detected receipt date, items, prices, categories, `printed_total`, `calculated_total`, and mismatch flag) to the user's phone UI.
   - If `receipt_date` is `null`, highlight the date input and prompt the user to enter when the receipt was bought.
   - Allow the user to edit the shop name, date, item names, prices (including negative numbers), and categories, add missing rows, or remove wrong rows, with live recalculation of the sum in the browser.
   - Only when the user clicks **Confirm & Save** does the backend finalize the record: generate the `added_at` UTC timestamp, save the compressed receipt image to disk, and insert into SQLite.
   - If the user cancels/abandons the draft, ensure no orphaned temp file or DB entry remains.

### B. Database Schema (SQLite — Two Relational Tables)
Enable `PRAGMA foreign_keys = ON;` on every connection. Create two tables:
1. **`receipts`**:
   - `receipt_id` (`INTEGER PRIMARY KEY AUTOINCREMENT`)
   - `shop` (`TEXT NOT NULL`)
   - `receipt_date` (`TEXT NOT NULL`, ISO `YYYY-MM-DD`)
   - `total` (`REAL NOT NULL` — final total after negative items)
   - `image_file_path` (`TEXT`, nullable once auto-deleted after 1 year)
   - `added_at` (`DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP`)
2. **`items`**:
   - `item_id` (`INTEGER PRIMARY KEY AUTOINCREMENT`)
   - `receipt_id` (`INTEGER NOT NULL`, `FOREIGN KEY (receipt_id) REFERENCES receipts(receipt_id) ON DELETE CASCADE`)
   - `item_name` (`TEXT NOT NULL`)
   - `price` (`REAL NOT NULL` — supports negative values for discounts, *Pfand*, coupons)
   - `category` (`TEXT NOT NULL`)

Include a **Receipt History / Management** view in the web UI where the user can inspect saved receipts, view the stored receipt image (if still within the 1-year retention window), and **delete an entire receipt by `receipt_id`** (which deletes the `receipts` row, cascades to `items`, and removes the stored image file from disk).

### C. Analytics & Client-Side Interactive Charts
- The backend exposes clean JSON aggregation endpoints accepting a `months` parameter (`1` through `12`, default `3`, filtered by `receipt_date`).
- **Do NOT render static chart images on the Raspberry Pi.** Return structured JSON to the phone browser and render interactive charts client-side using **Chart.js** (or **ECharts**):
  1. **Total money spent over the last X months** (monthly bar/line trend + grand total).
  2. **Money spent per shop in the last X months** (bar/doughnut chart + breakdown table).
  3. **Money spent per category in the last X months** (doughnut/horizontal bar chart + breakdown table).
- Structure the analytics API cleanly so additional charts can be added easily later.
- Implement all front end parts, which the user interacts with, in German.

### D. 1-Year Receipt Image Retention & Auto-Deletion
- Store compressed receipt images in a dedicated data directory (e.g., `data/receipts/`).
- Implement an automated retention job (runnable both on a daily background schedule inside the app and as a standalone CLI command `python -m app.maintenance cleanup-images`) that finds receipts whose stored image is older than **365 days** (based on `added_at` or `receipt_date`—document which and make retention days configurable via env var `IMAGE_RETENTION_DAYS=365`), deletes the image file from disk, and sets `image_file_path = NULL` in SQLite while preserving all database records and analytics data.

---

## 3. Security, Backups & GitHub Safety
1. **API Key Protection:**
   - Load `GEMINI_API_KEY` and all configuration exclusively from environment variables / `.env` file on the server.
   - Never hardcode keys, never log keys, and never send keys to the browser/frontend.
   - Add optional lightweight app authentication (e.g., `APP_PIN` or Basic Auth via `.env`) to protect the web UI on a local network.
2. **Automated SQLite Backups:**
   - Implement a cross-platform Python backup module (`python -m app.maintenance backup`) using `sqlite3.Connection.backup()` to safely snapshot the database into a local `backups/` folder with timestamps and configurable rotation (e.g., keep last 14 backups).
   - Add an optional cloud upload hook (supporting `rclone` for Google Drive / Nextcloud / OneDrive / S3, configurable via `.env`) and document how to schedule daily backups on the Raspberry Pi via `cron` or a `systemd` timer.
3. **`.gitignore` & Git Safety (CRITICAL):**
   - Create a thorough `.gitignore` that explicitly excludes:
     - `.env`, `.env.*` (except `!.env.example`)
     - `*.db`, `*.sqlite`, `*.sqlite3`, `*.db-wal`, `*.db-shm`
     - `data/`, `uploads/`, `backups/`
     - `rclone.conf`, `*.pem`, `*.key`, `credentials.json`, `token.json`
     - Python caches (`__pycache__/`, `.venv/`, `venv/`, `.pytest_cache/`, `*.pyc`), OS files (`.DS_Store`, `Thumbs.db`), and IDE configs.
   - Provide a sanitized `.env.example` containing placeholder values only (e.g., `GEMINI_API_KEY=your_api_key_here`).
   - Do **not** commit or push any real API keys or secrets. Before finishing, verify that no secrets exist in tracked files.

---

## 4. Automated Test Suite (Windows PC + Raspberry Pi)
Write a comprehensive `pytest` test suite under `tests/` that runs identically with `pytest` on both **Windows** and **Raspberry Pi (Linux)** without requiring internet access or a real Gemini API key:
- **Mocked Gemini API tests:** Mock the Gemini client to verify end-to-end receipt upload -> image resize/compress -> JSON parsing -> shop normalization -> negative prices (*Pfand*/discounts) -> total mismatch flagging (both matching and mismatching cases) -> missing receipt date fallback handling.
- **Database & Cascade Deletion tests:** Use isolated temporary SQLite databases (`tmp_path`) to test inserting receipts + items, querying analytics across `1..12` months, and verifying that deleting a `receipt_id` removes all linked items and deletes the image file on disk.
- **1-Year Image Cleanup tests:** Verify that images older than 365 days are deleted from disk and `image_file_path` is set to `NULL` while DB rows remain intact, and newer images are untouched.
- **Backup tests:** Verify that the SQLite backup command creates a valid, readable database copy on both Windows and Linux.
- **API & Security tests:** Use FastAPI `TestClient` to test endpoints, invalid file upload rejection, and verifying that `GEMINI_API_KEY` is never leaked in responses or templates.
- **Optional Live Smoke Test:** Add a separate `@pytest.mark.live` test (skipped by default unless explicitly invoked with `-m live` and a valid `.env`) so the user can test a real Gemini API call when ready.

---

## 5. Documentation (`README.md`)
Write a clear, practical `README.md` covering:
1. Architecture overview & features.
2. Local setup and running on **Windows PC** (PowerShell commands: creating `.venv`, installing `requirements.txt`, copying `.env.example` to `.env`, running `uvicorn`, running `pytest`).
3. Deployment on **Raspberry Pi 5** (Raspberry Pi OS 64-bit: setup, running as a `systemd` service on boot, accessing from a phone on the same Wi-Fi, and running `pytest` on the Pi).
4. Setting up automated SQLite backups (local + `rclone` cloud upload) and the daily 1-year image cleanup job.
5. **GitHub Safety Checklist:** Clear reminders to verify `.env` is ignored (`git status` / `git check-ignore -v .env`) before running `git push`.

---

## 6. Deliverables & Execution Rules
- Organize the project cleanly (`app/`, `app/static/`, `app/templates/`, `tests/`, `requirements.txt`, `.env.example`, `.gitignore`, `README.md`).
- Implement every feature completely—no placeholder `TODO` stubs in core flows.
- Run the full `pytest` suite after implementation and fix any failures before finishing.