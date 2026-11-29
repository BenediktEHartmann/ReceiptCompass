# Receipt Compass

A self-hosted, mobile-friendly grocery receipt tracker. It runs with FastAPI on a Raspberry Pi or Windows PC, uses SQLite without a separate database server, and can optionally read receipts with the Gemini API.

## Features and architecture

- `app/main.py`: FastAPI web server, REST API, optional PIN authentication, and scheduled cleanup.
- `app/receipts.py`: image orientation, JPEG compression, Gemini structured output, shop normalization, and total validation.
- `app/database.py`: SQLite schema, receipt and item storage, shop aliases, and spending analytics.
- `app/maintenance.py`: cross-platform SQLite backups and cleanup of expired receipt images.
- `app/templates/` and `app/static/`: mobile-friendly web interface with client-side Chart.js visualizations.

Receipts can be created by uploading up to 10 JPG/PNG images and/or PDF files, with a maximum of 10 pages per receipt. Select files or drag and drop them into the upload area. PDF pages are rendered with PyMuPDF. All pages are analyzed together as a single receipt, and the saved image is a combined JPEG. The default total upload limit is 12 MB and can be changed with `MAX_UPLOAD_BYTES`. Pages are resized to at most 1600 pixels and compressed as JPEG before analysis. Extracted details are held in memory as a temporary draft (60 minutes by default). The image and database record are saved only after confirmation; unconfirmed drafts do not create temporary files or database rows.

The interface supports German and English, selected using the German and UK flag buttons. All interface text, categories, history, and analytics labels are translated. The selected language is stored locally in the browser.

If a shop name is corrected during review, the original recognized name is saved as an alias for the confirmed shop. Future receipts will use the saved alias, and known shops are offered as suggestions. The alias is saved only when the receipt is confirmed. Categories are stored canonically in German: Produce, Dairy & Eggs, Meat & Fish, Bakery, Pantry, Snacks & Sweets, Beverages, Household & Cleaning, Personal Care, Deposits & Discounts, and Other. Existing English category names are migrated on database initialization. The application is designed for a single Uvicorn worker because drafts are held in process memory.

Items can also be added manually without an image. In the History view, export the database to a SQLite file or import a previous export. Import replaces the current database only after a backup has been created in the configured backups directory. Database files do **not** include receipt images; image files must be backed up separately if needed. Images are stored and cleaned up based on `added_at` (UTC), not the printed receipt date. When an image expires, its database path is cleared while the receipt, items, and analytics remain.

## Run locally on Windows

Requirements: Python 3.11 or newer. In PowerShell, from the project directory:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `GEMINI_API_KEY` in `.env`. The application starts without an API key, but receipt recognition requires a valid key. The default model is `gemini-3.5-flash-lite`. If an existing `.env` contains `GEMINI_MODEL=gemini-2.0-flash`, update it to `gemini-3.5-flash-lite`. Optionally, set `APP_PIN` to protect the site with HTTP Basic Auth (username `receipt`, password is the configured PIN).

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000
pytest
```

Open `http://localhost:8000`. To access it from a phone on the same Wi-Fi network, find the PC's local IP address and open `http://<PC-IP>:8000`. The Windows firewall and router must permit local network access.

## Raspberry Pi 5 (64-bit Raspberry Pi OS)

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip
mkdir -p ~/receipt-tracker
cd ~/receipt-tracker
# Copy the project files here or clone your repository.
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
nano .env
```

Set at least `GEMINI_API_KEY`, and optionally `APP_PIN`; secure the file with `chmod 600 .env`. Start the application for a test run:

```bash
source .venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000
pytest
```

Find the Pi's IP address with `hostname -I`, then open `http://<PI-IP>:8000` from a phone on the same Wi-Fi network.

To start the service automatically, create `/etc/systemd/system/receipt-tracker.service` (replace `pi` if your Linux user is different):

```ini
[Unit]
Description=Self-hosted grocery receipt tracker
After=network.target

[Service]
User=pi
WorkingDirectory=/home/pi/receipt-tracker
EnvironmentFile=/home/pi/receipt-tracker/.env
ExecStart=/home/pi/receipt-tracker/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=on-failure
RestartSec=5
UMask=0077

[Install]
WantedBy=multi-user.target
```

Enable the service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now receipt-tracker
sudo systemctl status receipt-tracker
```

## Backups and image cleanup

SQLite backups use the native `Connection.backup()` API and can be created on any supported platform:

```bash
python -m app.maintenance backup
python -m app.maintenance cleanup-images
```

Backups are stored in `backups/` by default; `BACKUP_KEEP` limits the number of local backups (14 by default). To optionally copy backups with rclone, install and configure rclone separately, set a value such as `RCLONE_REMOTE=gdrive:receipt-tracker`, and configure the remote for the service user. The backup command transfers new backups with `rclone copyto`; never store credentials or rclone configuration in the repository.

The server does not clean up images immediately at startup; cleanup runs daily afterward. Alternatively, schedule it externally. Example cron jobs for daily backup and cleanup (adjust paths as needed):

```cron
15 2 * * * cd /home/pi/receipt-tracker && /home/pi/receipt-tracker/.venv/bin/python -m app.maintenance backup
30 2 * * * cd /home/pi/receipt-tracker && /home/pi/receipt-tracker/.venv/bin/python -m app.maintenance cleanup-images
```

`IMAGE_RETENTION_DAYS` controls image retention (365 days by default). `DATABASE_PATH`, `RECEIPTS_DIR`, and `BACKUPS_DIR` can point to other local directories.

## Tests

The standard tests need neither internet access nor a real Gemini API key:

```bash
pytest
```

The live smoke test is excluded by default. With a valid `GEMINI_API_KEY` in `.env`, it can be run separately:

```bash
pytest -m live
```

## GitHub security checklist

Before pushing:

1. Check that `.env` is not tracked: `git status --short`.
2. Verify the ignore rule: `git check-ignore -v .env`.
3. Check staged files and commits for API keys, local databases, receipt images, backups, and credentials.

Only `.env.example` with placeholders belongs in the repository. API keys are read server-side from environment variables or `.env`; they are never rendered into templates or returned in API responses.
