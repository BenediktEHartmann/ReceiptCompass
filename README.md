# Self-Hosted Receipt and Expense Tracker

A mobile-first web application for personal receipts and expenses. FastAPI and SQLite run locally on Windows or on a Raspberry Pi 5 with 64-bit Raspberry Pi OS. Receipts can be entered manually or processed with optional Gemini-powered extraction.

## Architecture and features

- `app/main.py`: FastAPI web server, JSON API, optional PIN authentication, and daily cleanup.
- `app/database.py`: SQLite schema containing only `categories` and `expenses`, idempotent migration from older tables, and analytics queries.
- `app/receipts.py`: EXIF correction, image resizing to a maximum of 1600 pixels, JPEG compression, and Gemini Structured Outputs.
- `app/shops.py`: normalization of known recipients and automatic service suggestions.
- `app/maintenance.py`: portable SQLite backups using `Connection.backup()` and expired-image cleanup.
- `app/templates/` and `app/static/`: responsive frontend; Chart.js renders all charts in the smartphone browser.

Each expense consists of a category, recipient, service, date, and final cost. There are no subcategories or individual line items. Categories are entirely user-defined and have a color selected with the color wheel and an optional monthly budget. When deleting a category that is in use, the user must explicitly choose to reassign its expenses to “Uncategorized.”

Receipt extraction returns only `recipient_raw`, `date`, `total_cost`, and `suggested_service`; it does not identify a category or line items. The review form lets users correct the extracted fields before saving. The normalized recipient determines known service mappings (for example, REWE → “Grocery shopping,” Entega → “Energy & Internet,” and DM → “Drugstore”). For unknown recipients, the AI suggestion is used and can be changed at any time. Add custom aliases and mappings as JSON objects in `.env` using `RECIPIENT_ALIASES` and `RECIPIENT_SERVICE_MAP`.

Analytics has the “Overview” and “Category details” subtabs. Period filters support the last 1–12 months, year to date (YTD), and any historical individual month. Monthly budgets are scaled to the selected period: one month ×1, X months ×X, and YTD using the elapsed months in the selected year. Budget bars show the portion up to the budget in green and only the over-budget portion in red; categories without a budget have fully green bars and are marked “No budget.” Pie-chart legends and tooltips show both the amount in euros and the percentage. Category details include breakdowns by recipient and service, a timeline, and a receipt table with previews, editing, and deletion.

Photos and PDF files can be added using the file picker or drag and drop; multiple files for a receipt can be selected or dropped together. Uploaded photos and PDF pages are held in a temporary in-memory draft. The image file and database entry are not created until the user confirms and saves. Multi-page receipts can include up to 10 pages. `MAX_UPLOAD_BYTES` limits the upload size (12 MiB by default). The application is designed for a single Uvicorn worker because drafts are kept in process memory.

## Local setup on Windows

Python 3.11 or later is required. Run the following in PowerShell from the project directory:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Add a Gemini API key to `.env` as `GEMINI_API_KEY` to enable optional AI extraction. The default model is `GEMINI_MODEL=gemini-3.5-flash-lite`; you can change the model server-side. Manual entry, categories, history, and analytics continue to work without an API key. To protect access on your local network, set `APP_PIN`; HTTP Basic Authentication uses the username `receipt` and the PIN as the password.

Start the server in terminal 1:

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Run the tests in terminal 2:

```powershell
pytest
```

Open `http://localhost:8000`. To access the app from a smartphone on the same Wi-Fi network, open `http://<PC-IP>:8000`; the Windows firewall and router must allow local access.

## Raspberry Pi 5 (64-bit Raspberry Pi OS)

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip
mkdir -p ~/expense-tracker
cd ~/expense-tracker
# Clone or copy the project files to the Pi
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
nano .env
chmod 600 .env
```

Set `GEMINI_API_KEY` and `APP_PIN` if needed. Before running the app as a service, run `pytest`. The app is available on your Wi-Fi network at `http://<PI-IP>:8000`.

Example `/etc/systemd/system/expense-tracker.service` (adjust the user and paths):

```ini
[Unit]
Description=Self-hosted Receipt and Expense Tracker
After=network.target

[Service]
User=pi
WorkingDirectory=/home/pi/expense-tracker
EnvironmentFile=/home/pi/expense-tracker/.env
ExecStart=/home/pi/expense-tracker/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=on-failure
RestartSec=5
UMask=0077

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now expense-tracker
sudo systemctl status expense-tracker
```

## Backups and image retention

SQLite backups and image cleanup can be run on Windows or Linux:

```powershell
python -m app.maintenance backup
python -m app.maintenance cleanup-images
```

On Linux, run the same commands using the virtual environment. Backups are stored in `backups/` by default; `BACKUP_KEEP=14` sets the rotation limit. An optional `RCLONE_REMOTE` (for example, `gdrive:expense-tracker`) uploads new backups to a configured remote using `rclone copyto`. Configure rclone for the same service user; never put credentials or `rclone.conf` in the repository.

The app's built-in cleanup task runs daily. Images older than `IMAGE_RETENTION_DAYS` (365 days by default, measured from `added_at`) are deleted and their `image_file_path` is cleared; expense and analytics data are retained. Alternatively, schedule both CLI tasks externally each day, for example with `crontab -e`:

```cron
15 2 * * * cd /home/pi/expense-tracker && /home/pi/expense-tracker/.venv/bin/python -m app.maintenance backup
30 2 * * * cd /home/pi/expense-tracker && /home/pi/expense-tracker/.venv/bin/python -m app.maintenance cleanup-images
```

A SQLite backup does not include receipt images. Back up `data/receipts/` separately if you want to keep images longer than the automatic retention period. Storage locations can be configured with `DATABASE_PATH`, `RECEIPTS_DIR`, and `BACKUPS_DIR`.

## Tests

The standard test suite requires neither internet access nor a real Gemini API key. Gemini calls are mocked; tests cover image compression, structured fields, categories, hex colors, budgets, aggregation, historical periods, migration, safe deletion, image cleanup, and SQLite backups, among other features:

```powershell
pytest
```

The separate live test is excluded by default and requires a real `GEMINI_API_KEY`:

```powershell
pytest -m live
```

## GitHub security checklist

Before every `git push`:

1. Review `git status --short`.
2. Verify that `.env` is ignored with `git check-ignore -v .env`.
3. Check staged changes for API keys, secrets, databases, receipt images, backups, and credentials.

Only `.env.example`, containing placeholders, should be committed. `GEMINI_API_KEY` and `APP_PIN` are read server-side from `.env` or environment variables only; they are never included in HTML or API responses.
