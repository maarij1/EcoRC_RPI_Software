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

This workspace is not currently initialized as a Git repository. From the
Windows project folder, create an empty GitHub repository, then publish the
project:

```powershell
Set-Location "E:\stratup projects\EcoRC\ecorc-kiosk"
git init -b main
git status --short
git add .
git status --short
git commit -m "Initial EcoRC kiosk app"
git remote add origin git@github.com:YOUR_ACCOUNT/YOUR_REPOSITORY.git
git push -u origin main
```

Use your GitHub SSH URL (or configure GitHub authentication before pushing).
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
- Project directory: `/home/pi/ecorc-kiosk`
- Python executable: `/home/pi/ecorc-kiosk/.venv/bin/python`

The `EcoRC` account must be able to read and execute the project files and write
to its `logs/` directory, even though the project path is under `/home/pi`.

### Keep kiosk files on the existing root filesystem

Keep the kiosk installation together under `/home/pi/ecorc-kiosk` on the Pi's
existing root filesystem. The source, NCNN model, `.venv`, `secrets/`, and
`logs/` all stay there; do not create or mount a separate partition or external
drive for the model or application data. Leave Raspberry Pi OS's boot partition
and partition layout unchanged.

### 1. Install the project

On the Pi, use Raspberry Pi OS 64-bit and Python 3.11 or newer. Install the
basic tools and clone your repository:

```bash
sudo apt update
sudo apt install -y git python3-venv python3-dev
cd /home/pi
git clone git@github.com:YOUR_ACCOUNT/YOUR_REPOSITORY.git ecorc-kiosk
cd /home/pi/ecorc-kiosk
```

For a private repository, configure SSH access for the Pi account before
cloning. Alternatively, transfer the project folder directly and omit `git
clone`.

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

Create `/home/pi/ecorc-kiosk/secrets/kiosk.env` with the HTTPS API URL and the
kiosk API key supplied by your backend operator:

```text
ECORC_API_BASE_URL=https://your-backend.example
ECORC_API_KEY=replace-with-the-real-kiosk-key
```

Protect the file and ensure it is not committed:

```bash
chmod 600 /home/pi/ecorc-kiosk/secrets/kiosk.env
```

The service unit requires this file. Never put the real API key in GitHub,
source code, or a command shown in a public issue.

### 4. Install the systemd user service

Run these commands while logged in as `EcoRC` in the Raspberry Pi graphical
session:

```bash
mkdir -p ~/.config/systemd/user
cp /home/pi/ecorc-kiosk/deploy/systemd/ecorc-kiosk.service \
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
`/home/pi/ecorc-kiosk/logs/ecorc-kiosk.log`. To stop or disable auto-start:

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
