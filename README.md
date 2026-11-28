# EcoRC_RPI_Software - EcoRC Kiosk

Raspberry Pi 5 kiosk app for e-waste deposits and large-item pickup requests.
The UI is built with PySide6; camera classification uses the existing trained
10-class classifier exported to NCNN; account, deposit, pickup, and bin-status
operations use the HTTPS backend API.

## Important: do not train on the Pi

The classifier has already been trained and exported on the development PC.
**The Raspberry Pi only runs inference; it must not train or export the model.**

- Runtime model: `models/best_ncnn_model/`
- Preserved original checkpoint: `models/best.pt` (kept as a backup/source)
- Do not run `training/train.py` or `training/export_ncnn.py` on the Pi.
- Do not copy the dataset or training run outputs to the Pi.
- The classifier examines the full camera frame; it does not locate an item or
  isolate a hand-held object. Keep the item centered and the background clear.

The Windows evaluation of the retained model reported validation top-1/top-5
accuracy of 0.9667/1.0000 and test top-1/top-5 accuracy of 0.9333/1.0000. These
are not Raspberry Pi camera results.

## GitHub or direct copy?

**Recommended:** use a private GitHub repository for repeatable installs and
updates, provided the repository contains both `models/best.pt` and the complete
`models/best_ncnn_model/` directory. The current model files are small enough
for a normal GitHub repository; Git LFS is not needed for them.

The project is published at
[`maarij1/EcoRC_RPI_Software`](https://github.com/maarij1/EcoRC_RPI_Software)
on the `main` branch. To publish later changes from the Windows project folder:

```powershell
Set-Location "E:\stratup projects\EcoRC\ecorc-kiosk"
git status --short
git add .
git status --short
git commit -m "Describe your update"
git push origin main
```

Configure GitHub authentication before pushing.
Do not put a personal access token in a command, source file, or this README.
The `.gitignore` keeps `secrets/`, datasets, training outputs, virtual
environments, and the base training weights out of Git while retaining the
approved `best.pt` and NCNN runtime model.

For a one-off install, or if you do not want to use GitHub, copy/transfer the
project to the Pi with `scp` or a USB drive. In either case, verify that
`models/best_ncnn_model/model.ncnn.param` and
`models/best_ncnn_model/model.ncnn.bin` are present on the Pi.

## Raspberry Pi installation

The configured deployment paths are:

- Linux account running the user service: `EcoRC`
- Default project directory: `~/ecorc-kiosk`
- Python executable: `<project-directory>/.venv/bin/python`

The code, NCNN model, `.venv`, secrets, and logs stay together in the chosen
project directory on the Pi's existing SD-card filesystem. The default is
under `EcoRC`'s home directory. This setup does not create, format, or mount a
separate partition.

Choose the project directory once before installing. The example uses
`$HOME/ecorc-kiosk`; change the value if you prefer another absolute path.
Choose a path without spaces, and make sure the `EcoRC` account can write to
it. Keep this variable set in the same terminal for the following commands:

```bash
export ECORC_PROJECT_DIR="$HOME/ecorc-kiosk"
```

### 1. Install the project on the existing SD card

On Raspberry Pi OS 64-bit with Python 3.11 or newer:

Run the clone and setup commands as `EcoRC`; use `sudo` only where shown.
If the chosen location is outside `EcoRC`'s writable directories, prepare it
first so the account owns the target directory:

```bash
sudo mkdir -p "$ECORC_PROJECT_DIR"
sudo chown EcoRC:EcoRC "$ECORC_PROJECT_DIR"
```

Configure SSH access for `EcoRC` before cloning the private repository.
Alternatively, transfer the repository contents directly into
`$ECORC_PROJECT_DIR`.

```bash
sudo apt update
sudo apt install -y git python3-venv python3-dev
mkdir -p "$(dirname "$ECORC_PROJECT_DIR")"
git clone git@github.com:maarij1/EcoRC_RPI_Software.git "$ECORC_PROJECT_DIR"
cd "$ECORC_PROJECT_DIR"
```

### 2. Create the Python environment and install runtime dependencies

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Installing dependencies does **not** train the model. The app loads the
pre-exported NCNN model from `models/best_ncnn_model/` for inference only.

### 3. Configure the backend secret

Create the ignored secrets directory and its environment file:

```bash
mkdir -p "$ECORC_PROJECT_DIR/secrets"
nano "$ECORC_PROJECT_DIR/secrets/kiosk.env"
```

Put the HTTPS API URL and kiosk API key supplied by your backend operator in
that file:

```text
ECORC_API_BASE_URL=https://your-backend.example
ECORC_API_KEY=replace-with-the-real-kiosk-key
```

Protect the file and ensure it is not committed:

```bash
chmod 600 "$ECORC_PROJECT_DIR/secrets/kiosk.env"
```

The service unit requires this file. Never put the real API key in GitHub,
source code, or a command shown in a public issue.

### 4. Install the systemd user service

Run these commands while logged in as `EcoRC` in the Raspberry Pi graphical
session:

```bash
mkdir -p ~/.config/systemd/user
cp "$ECORC_PROJECT_DIR/deploy/systemd/ecorc-kiosk.service" \
  ~/.config/systemd/user/ecorc-kiosk.service
```

The copied service defaults to `%h/ecorc-kiosk`. If you chose a different
directory, edit the unit before enabling it:

```bash
nano ~/.config/systemd/user/ecorc-kiosk.service
```

Set `WorkingDirectory`, `EnvironmentFile`, and `ExecStart` to the chosen
absolute project path. For example, if `ECORC_PROJECT_DIR` is
`/home/EcoRC/apps/ecorc-kiosk`, use:

```ini
WorkingDirectory=/home/EcoRC/apps/ecorc-kiosk
EnvironmentFile=/home/EcoRC/apps/ecorc-kiosk/secrets/kiosk.env
ExecStart=/home/EcoRC/apps/ecorc-kiosk/.venv/bin/python /home/EcoRC/apps/ecorc-kiosk/main.py
```

Then enable the service:

```bash
systemctl --user daemon-reload
systemctl --user enable --now ecorc-kiosk.service
```

The unit starts with the graphical session and restarts the kiosk if it exits.
Check its status and logs with:

```bash
systemctl --user status ecorc-kiosk.service
journalctl --user -u ecorc-kiosk.service -f
```

The application writes rotating logs to
the `logs/ecorc-kiosk.log` file inside the chosen project directory. To update
from GitHub later, use the same path you selected during installation:

```bash
ECORC_PROJECT_DIR="/path/to/your/ecorc-kiosk"
cd "$ECORC_PROJECT_DIR"
git pull --ff-only
```

To stop or disable auto-start:

```bash
systemctl --user stop ecorc-kiosk.service
systemctl --user disable ecorc-kiosk.service
```

## Hardware wiring notes

GPIO numbers are BCM numbering:

| Component | BCM GPIO | Note |
|---|---:|---|
| Ultrasonic trigger | 23 | HC-SR04-type sensor |
| Ultrasonic echo | 24 | Use a 5 V-to-3.3 V divider or a 3.3 V-compatible sensor |
| Flap servo | 18 | Use a separate 5 V supply and common ground with the Pi |
| Inner LED control | 17 | Configured active-high for a MOSFET/NPN driver |

Do not power the servo or high-current LEDs directly from a Pi GPIO pin. Check
the actual driver polarity and wiring before powering the kiosk.

## Current validation status

Phase 0 camera/fullscreen checks were confirmed on the Pi. The remaining Pi
hardware, camera-classification, API, service, and soak tests have **not** been
run yet; they are deferred until the app is ready for final Pi testing. The
classifier is preserved and must not be retrained on the Pi.
