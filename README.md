# Self-Hosted Beleg- und Ausgaben-Tracker

Mobile-first-Webanwendung für private Belege und Ausgaben. FastAPI und SQLite laufen lokal auf Windows oder auf einem Raspberry Pi 5 mit 64-bit Raspberry Pi OS; Belege können manuell oder mit optionaler Gemini-Erkennung erfasst werden.

## Architektur und Funktionen

- `app/main.py`: FastAPI-Webserver, JSON-API, optionale PIN-Authentifizierung und tägliche Bereinigung.
- `app/database.py`: SQLite-Schema mit ausschließlich `categories` und `expenses`, idempotente Migration älterer Tabellen und Auswertungsabfragen.
- `app/receipts.py`: EXIF-Korrektur, Bildskalierung auf maximal 1600 Pixel, JPEG-Komprimierung und Gemini Structured Outputs.
- `app/shops.py`: Normalisierung bekannter Zahlungsempfänger und automatisch vorausgefüllte Leistungen.
- `app/maintenance.py`: portable SQLite-Backups über `Connection.backup()` sowie Bereinigung abgelaufener Bilder.
- `app/templates/` und `app/static/`: responsives Frontend; Chart.js rendert alle Diagramme im Browser des Smartphones.

Jeder Eintrag besteht aus Kategorie, Zahlungsempfänger, Leistung, Datum und Endkosten. Es gibt weder Unterkategorien noch Einzelartikel. Kategorien sind vollständig nutzerdefiniert und enthalten eine Farbrad-Farbe sowie ein optionales Monatsbudget. Beim Löschen einer verwendeten Kategorie muss die Zuordnung ausdrücklich auf „Unkategorisiert“ gesetzt werden.

Die Beleg-KI liefert ausschließlich `recipient_raw`, `date`, `total_cost` und `suggested_service`; sie erkennt keine Kategorie und keine Artikel. Das Prüf- und Zuordnungsformular erlaubt Korrekturen vor dem Speichern. Der normalisierte Empfänger steuert bekannte Leistungszuordnungen (zum Beispiel REWE → „Lebensmitteleinkauf“, Entega → „Energie & Internet“, DM → „Drogerie“). Unbekannte Empfänger behalten den KI-Vorschlag, den Nutzer jederzeit ändern können. Eigene Varianten und Mappings können mit `RECIPIENT_ALIASES` beziehungsweise `RECIPIENT_SERVICE_MAP` als JSON-Objekte in `.env` ergänzt werden.

Die Auswertung hat die Untertabs „Übersicht“ und „Kategorie-Details“. Zeitraumfilter unterstützen 1–12 letzte Monate, YTD und beliebige historische Einzelmonate. Monatsbudgets werden über den Zeitraum skaliert: Monatsansicht ×1, X-Monatsansicht ×X, YTD mit den abgelaufenen Monaten des gewählten Jahres. Budgetbalken zeigen den Anteil bis zum Budget grün und nur die Überschreitung rot; Kategorien ohne Budget sind vollständig grün und als „Kein Budget“ markiert. Tortendiagramm-Legenden und Tooltips enthalten Euro-Betrag und Prozentanteil. Kategorie-Details enthalten Aufschlüsselungen nach Zahlungsempfänger und Leistung, zeitlichen Verlauf und eine Belegtabelle mit Vorschau, Bearbeiten und Löschen.

Fotos und PDF-Dateien können über die Dateiauswahl oder per Drag-and-Drop hinzugefügt werden; mehrere Dateien eines Belegs lassen sich gemeinsam auswählen oder ablegen. Hochgeladene Fotos und PDF-Seiten werden als temporärer Arbeitsspeicher-Entwurf gehalten; Bilddatei und Datenbankeintrag werden erst nach „Bestätigen & Speichern“ angelegt. Mehrseitige Belege können über bis zu 10 Seiten eingereicht werden. `MAX_UPLOAD_BYTES` begrenzt die Uploadgröße (Standard 12 MiB). Das Programm ist für einen Uvicorn-Worker ausgelegt, da Entwürfe im Prozessspeicher liegen.

## Lokale Einrichtung unter Windows

Voraussetzung ist Python 3.11 oder neuer. PowerShell im Projektverzeichnis:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Trage einen Gemini-Schlüssel in `.env` als `GEMINI_API_KEY` ein, um die optionale KI-Erkennung zu aktivieren. Der Standard ist `GEMINI_MODEL=gemini-3.5-flash-lite`; der Modellname kann serverseitig angepasst werden. Ohne API-Schlüssel funktionieren manuelle Eingabe, Kategorien, Verlauf und Auswertung weiterhin. Für Zugriff im lokalen Netz kann `APP_PIN` gesetzt werden; die HTTP-Basic-Auth verwendet den Benutzernamen `receipt` und den PIN als Passwort.

Starte den Server in Terminal 1:

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Führe die Tests in Terminal 2 aus:

```powershell
pytest
```

Öffne `http://localhost:8000`. Für ein Smartphone im selben WLAN öffne `http://<IP-DES-PC>:8000`; Windows-Firewall und Router müssen den lokalen Zugriff erlauben.

## Raspberry Pi 5 (Raspberry Pi OS 64-bit)

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip
mkdir -p ~/ausgaben-tracker
cd ~/ausgaben-tracker
# Projektdateien klonen oder auf den Pi kopieren
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
nano .env
chmod 600 .env
```

Setze bei Bedarf `GEMINI_API_KEY` und `APP_PIN`. Vor dem dauerhaften Betrieb zuerst `pytest` und anschließend den Dienst starten. Im WLAN erreichst du die App unter `http://<PI-IP>:8000`.

Beispiel für `/etc/systemd/system/ausgaben-tracker.service` (Benutzer und Pfade anpassen):

```ini
[Unit]
Description=Self-hosted Beleg- und Ausgaben-Tracker
After=network.target

[Service]
User=pi
WorkingDirectory=/home/pi/ausgaben-tracker
EnvironmentFile=/home/pi/ausgaben-tracker/.env
ExecStart=/home/pi/ausgaben-tracker/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=on-failure
RestartSec=5
UMask=0077

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now ausgaben-tracker
sudo systemctl status ausgaben-tracker
```

## Backups und Bildaufbewahrung

Backups der SQLite-Datenbank und Bildbereinigung lassen sich plattformübergreifend ausführen:

```powershell
python -m app.maintenance backup
python -m app.maintenance cleanup-images
```

Unter Linux dieselben Befehle mit der virtuellen Umgebung ausführen. Backups liegen standardmäßig in `backups/`; `BACKUP_KEEP=14` begrenzt die Rotation. Ein optionaler `RCLONE_REMOTE` (z. B. `gdrive:ausgaben-tracker`) kopiert neue Backups mit `rclone copyto` in ein konfiguriertes Remote. Rclone muss für denselben Dienstbenutzer eingerichtet sein; Zugangsdaten und `rclone.conf` gehören niemals ins Repository.

Der App-interne Bereinigungslauf startet täglich. Bilder älter als `IMAGE_RETENTION_DAYS` (Standard 365 Tage, gemessen ab `added_at`) werden gelöscht und ihr `image_file_path` geleert; die Ausgaben- und Auswertungsdaten bleiben erhalten. Alternativ können beide CLI-Aufgaben täglich extern geplant werden, zum Beispiel über `crontab -e`:

```cron
15 2 * * * cd /home/pi/ausgaben-tracker && /home/pi/ausgaben-tracker/.venv/bin/python -m app.maintenance backup
30 2 * * * cd /home/pi/ausgaben-tracker && /home/pi/ausgaben-tracker/.venv/bin/python -m app.maintenance cleanup-images
```

Ein SQLite-Backup enthält keine Belegbilder. Sichere `data/receipts/` separat, wenn Bilder länger als die automatische Aufbewahrungszeit erhalten bleiben sollen. Speicherorte sind mit `DATABASE_PATH`, `RECEIPTS_DIR` und `BACKUPS_DIR` konfigurierbar.

## Tests

Die Standardtests benötigen weder Internetzugang noch einen echten Gemini-Schlüssel. Der Gemini-Aufruf wird in Tests gemockt; getestet werden unter anderem Bildkomprimierung, strukturierte Felder, Kategorien, Hex-Farben, Budgets, Aggregationen, historische Zeiträume, Migration, sichere Löschung, Bildbereinigung und SQLite-Backup:

```powershell
pytest
```

Der separate Live-Test ist standardmäßig ausgeschlossen und erfordert einen echten `GEMINI_API_KEY`:

```powershell
pytest -m live
```

## GitHub-Sicherheitscheckliste

Vor jedem `git push`:

1. `git status --short` prüfen.
2. Mit `git check-ignore -v .env` sicherstellen, dass `.env` ignoriert wird.
3. Gestagte Änderungen auf API-Schlüssel, Secrets, Datenbanken, Belegbilder, Backups und Zugangsdaten prüfen.

Nur `.env.example` mit Platzhaltern wird versioniert. `GEMINI_API_KEY` und `APP_PIN` werden ausschließlich serverseitig aus `.env` oder Umgebungsvariablen gelesen und nie in HTML oder API-Antworten ausgegeben.
