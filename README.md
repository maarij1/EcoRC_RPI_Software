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

## Raspberry Pi installation

These steps use the existing SD-card filesystem and work for any Linux account
that can access the repository. The default `git clone` folder is
`EcoRC_RPI_Software` under that account's home directory.

If the GitHub repository is private, the account must be granted access and
authenticated before cloning. The repository contains the trained model; the
Pi only runs inference and must not train or export it.

### 1. Clone and install dependencies

On Raspberry Pi OS 64-bit with Python 3.11 or newer, run:

```bash
sudo apt update
sudo apt install -y git python3-venv python3-dev
git clone https://github.com/maarij1/EcoRC_RPI_Software.git
cd EcoRC_RPI_Software
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 2. Configure the backend secret

Create `secrets/kiosk.env` with the HTTPS API URL and kiosk API key supplied by
your backend operator:

```bash
mkdir -p secrets
nano secrets/kiosk.env
```

The file should contain:

```text
ECORC_API_BASE_URL=https://your-backend.example
ECORC_API_KEY=replace-with-the-real-kiosk-key
```

Protect the file:

```bash
chmod 600 secrets/kiosk.env
```

Never put the real API key in GitHub, source code, or a public issue.

### 3. Run the kiosk

Run this from the Raspberry Pi graphical desktop, inside the cloned project
directory. Load the private settings into the shell, then start the app:

```bash
source .venv/bin/activate
set -a
source secrets/kiosk.env
set +a
python main.py
```

The app loads the pre-exported NCNN model from
`models/best_ncnn_model/`; dependency installation does **not** train the model.
Rotating logs are written to `logs/ecorc-kiosk.log`.

### Optional: start automatically with the graphical session

The systemd user service below assumes the default clone directory:

```bash
mkdir -p ~/.config/systemd/user
cp "$HOME/EcoRC_RPI_Software/deploy/systemd/ecorc-kiosk.service" \
  ~/.config/systemd/user/ecorc-kiosk.service
systemctl --user daemon-reload
systemctl --user enable --now ecorc-kiosk.service
```

The service reads `secrets/kiosk.env` and starts the app when the graphical
session starts. Check its status and logs with:

```bash
systemctl --user status ecorc-kiosk.service
journalctl --user -u ecorc-kiosk.service -f
```

Update the cloned project later with:

```bash
cd "$HOME/EcoRC_RPI_Software"
git pull --ff-only
```

Stop or disable auto-start with:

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
