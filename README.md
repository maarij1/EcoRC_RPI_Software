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
- Project directory: `~/ecorc-kiosk`
- Python executable: `~/ecorc-kiosk/.venv/bin/python`

The code, NCNN model, `.venv`, secrets, and logs stay together under the
`EcoRC` account's home directory on the Pi's existing SD-card filesystem. This
setup does not create, format, or mount a separate partition.

### 1. Install the project on the existing SD card

On Raspberry Pi OS 64-bit with Python 3.11 or newer:

Run the clone and setup commands as `EcoRC`; use `sudo` only where shown.

```bash
sudo apt update
sudo apt install -y git python3-venv python3-dev
cd "$HOME"
git clone git@github.com:maarij1/EcoRC_RPI_Software.git ecorc-kiosk
cd "$HOME/ecorc-kiosk"
```

Configure SSH access for `EcoRC` before cloning the private repository.
Alternatively, transfer the repository contents directly into this directory.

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
mkdir -p "$HOME/ecorc-kiosk/secrets"
nano "$HOME/ecorc-kiosk/secrets/kiosk.env"
```

Put the HTTPS API URL and kiosk API key supplied by your backend operator in
that file:

```text
ECORC_API_BASE_URL=https://your-backend.example
ECORC_API_KEY=replace-with-the-real-kiosk-key
```

Protect the file and ensure it is not committed:

```bash
chmod 600 "$HOME/ecorc-kiosk/secrets/kiosk.env"
```

The service unit requires this file. Never put the real API key in GitHub,
source code, or a command shown in a public issue.

### 4. Install the systemd user service

Run these commands while logged in as `EcoRC` in the Raspberry Pi graphical
session:

```bash
mkdir -p ~/.config/systemd/user
cp "$HOME/ecorc-kiosk/deploy/systemd/ecorc-kiosk.service" \
  ~/.config/systemd/user/ecorc-kiosk.service
systemctl --user daemon-reload
systemctl --user enable --now ecorc-kiosk.service
```

The unit starts with the graphical session and restarts the kiosk if it exits.
Check its status and logs with:

```bash
systemctl --user status ecorc-kiosk.service
journalctl --user -u ecorc-kiosk.service -f
```

The application also writes rotating logs to
`~/ecorc-kiosk/logs/ecorc-kiosk.log`. To update from GitHub:

```bash
cd "$HOME/ecorc-kiosk"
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
