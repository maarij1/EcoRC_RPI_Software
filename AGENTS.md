# AGENTS.md - Eco RC Kiosk Bin

Persistent instructions for AI coding agents (GitHub Copilot, etc.) working in this repo.
Read this fully before writing any code.

## 1. Project summary
An e-waste kiosk bin that runs ONLY on a **Raspberry Pi 5**. A user logs in (QR code OR
typing their account ID), then either:
- **drops a small e-waste item** (verified by YOLOv8, flap opens, points are added), or
- **requests a collector pickup** for big e-waste (washing machine, fan, TV, monitor, etc.).

User data lives in **PostgreSQL**. The kiosk NEVER talks to PostgreSQL directly: it calls a
small **backend REST API** (the website backend, e.g. Django REST) that reads/writes PostgreSQL.

## 2. Fixed tech stack (do not change or add alternatives)
| Area | Choice |
|---|---|
| Device | Raspberry Pi 5, Raspberry Pi OS 64-bit |
| Language | Python 3.11+ |
| UI | PySide6 (Qt Widgets, NOT QML) |
| Detection | YOLOv8 nano (`ultralytics`), exported to NCNN for inference on the Pi |
| Camera / QR | OpenCV (`cv2.VideoCapture`, `cv2.QRCodeDetector`) |
| GPIO | `gpiozero` with `lgpio` pin factory (NOT RPi.GPIO, NOT pigpio) |
| Database | PostgreSQL (server side only, behind the backend API) |
| Kiosk -> backend | `requests` over HTTPS to the backend REST API |
| Hardware | Camera, touchscreen/LCD, ONE HC-SR04-type ultrasonic sensor (bin full), inner LEDs, ONE servo (flap) |

YOLO training happens on Google Colab (GPU). Everything else is built and tested on the Pi.

## 3. Golden rules
1. **Keep it simple.** Plain functions, small classes, no design patterns for their own sake.
2. **Keep it lightweight.** Minimal libraries, nano model, 5-10 FPS inference is enough,
   release the camera when not scanning, no busy loops.
3. **Pi 5 only.** No laptop/desktop support, no mock hardware modes, no cross-platform code.
4. **One state machine** (`Enum` + a single `set_state()`) drives the whole flow.
5. **One background thread** for camera + YOLO (`QThread`). API calls run in a small worker
   (`QThread`/`QRunnable`) so the UI never freezes. No other threading.
6. **All settings in `config.py`** (pins, thresholds, angles, timeouts, class names,
   API base URL, kiosk ID). No magic numbers in code.
7. **No secrets in git.** The kiosk API key lives in `secrets/` or an env file (git-ignored).
   The Pi holds NO database credentials.
8. **Work phase by phase.** Finish the current phase, give a test checklist, then STOP
   and wait for "Phase N passed". Never start the next phase on your own.
9. **Do not refactor files from earlier phases** unless the current phase requires it.
10. **Ask before assuming** when something is ambiguous.
11. **The server decides points.** The kiosk sends only the waste type; the backend
    calculates and adds points. Never trust the kiosk to send a points value.

## 4. Folder structure
```text
ecorc-kiosk/
  AGENTS.md
  config.py
  main.py
  requirements.txt
  training/            # data.yaml, train.py (Colab), test_model.py (Pi)
  models/              # best.pt, best_ncnn_model/
  secrets/             # kiosk API key (git-ignored)
  core/
    states.py          # State enum + kiosk state machine
    detector.py        # YOLOv8 wrapper
    qr_scanner.py
    api_client.py      # ALL backend API calls live here
  hardware/
    sensors.py         # ultrasonic: is_bin_full()
    leds.py            # leds_on(), leds_off()
    servo.py           # open_flap(), close_flap()
  ui/
    main_window.py     # QStackedWidget, one page per screen
    screens.py
    keypad.py          # simple on-screen keypad for typing the account ID
    camera_thread.py   # QThread: frames + YOLO
  tests/               # one small test script per phase
```

## 5. Login (two ways, one function)
- The user gets a **6-character account ID** (e.g. `2BA63D`) when creating an account on the website.
- The website's QR code contains the **same account ID** as plain text.
- Kiosk login screen has two buttons: **Scan QR** and **Enter ID**. Both end in the same call:
  `api_client.login(account_id) -> {valid, display_name}`.
- Enter ID uses our own simple on-screen keypad (`ui/keypad.py`, characters A-Z and 0-9
  without look-alikes), not the OS virtual keyboard. Convert input to uppercase.
- Security: after 3 wrong IDs, lock the login screen for 30 seconds. On success show only
  a masked greeting (e.g. "Welcome, M***"), never the user's address, phone or full details.

## 6. Kiosk workflow (state machine)
```text
READY -> CHECK_SPACE -> INSTRUCTION -> LOGIN_CHOICE [Scan QR | Enter ID]
  -> [ID valid?]
     no  -> ERROR("Invalid ID") -> READY
     yes -> MAIN_MENU [Drop e-waste | Request big item pickup]

Drop e-waste path:
  WASTE_SCAN -> [e-waste valid?]
     no  -> ERROR("Not e-waste") -> READY
     yes -> OPEN_FLAP -> USER_SELECTS_TYPE -> SYSTEM_DETECTS_TYPE -> [types match?]
        no  -> ERROR("Mismatch") -> READY
        yes -> ASK_DONATE_OR_REDEEM (Donate / Add to Account)
               -> ADD_POINTS (API) -> LEDS_OFF -> SHOW_QR_AND_THANK_YOU -> READY

Pickup path (no camera detection, no flap):
  PICKUP_SELECT_ITEM -> PICKUP_CONFIRM -> SUBMIT_PICKUP (API)
     fail -> ERROR("Could not send request") -> READY
     ok   -> PICKUP_DONE (show request number) -> READY
```
- Power on: start in READY, flap closed, inner LEDs on.
- CHECK_SPACE: ultrasonic check. If full, report `bin_full=true` to the backend and show
  "Bin full" on the MAIN_MENU: the Drop e-waste button is disabled, but the big item
  pickup request still works (it needs no bin space).
- Error screens show for 3 seconds, then return to READY.
- Returning to READY ALWAYS resets: flap closed, LEDs on, camera released.
- Global watchdog: any state stuck over 60 s resets to READY.
- If the backend/internet fails: friendly error, do NOT open the flap, return to READY.

## 7. Big e-waste pickup request
- Item choices (buttons): Washing machine, TV, Monitor, Fan, Refrigerator, Air conditioner, Other.
  List lives in `config.py`.
- Flow: choose item -> optional quantity (1-5, default 1) -> confirm -> submit.
- The pickup address and phone come from the user's profile on the server (set on the website).
  The kiosk does NOT type or display addresses. If the profile has no address, the backend
  replies with an error and the kiosk shows "Please add your address on the website".
- Backend creates a `pickup_requests` row with status `pending`. A collector later sees it
  in the website/admin dashboard (outside the kiosk's scope).
- Kiosk shows the request number on screen at the end.

## 8. Hardware conventions
**Ultrasonic sensor (bin full)**
- `gpiozero.DistanceSensor` with lgpio factory, `max_distance=1`.
- Read ONCE in CHECK_SPACE: 5 readings 0.05 s apart, use the MEDIAN (cm).
- Full if `median < BIN_FULL_DISTANCE_CM`. On sensor failure retry once, then treat as
  "not full" and log a warning.
- ECHO pin is 5V: needs a voltage divider (1k + 2k) or a 3.3V sensor.

**Servo (flap)**
- `gpiozero.AngularServo`, lgpio factory, pulse widths 0.5 ms - 2.5 ms (calibrate if needed).
- Only two functions: `open_flap()`, `close_flap()`. After each move wait 0.5 s then set
  `servo.value = None` to stop PWM and avoid jitter.
- Flap closes at startup, on timeout, on any error, and on return to READY.
- Power the servo from a separate 5V supply with common ground to the Pi.

**LEDs**: `leds_on()` / `leds_off()` only.

## 9. Detection conventions
- Model: `yolov8n`, trained on Colab, exported with `model.export(format="ncnn")`.
- Inference `imgsz` 320-416, confidence threshold from `config.py`.
- `detector.detect(frame) -> (label, confidence) | None`.
- Accept a result only after N consecutive agreeing frames (default 5).
- Match rule: detected class must equal the class the user selected.
- Training images must come from the same camera, bin, and LED lighting as the final kiosk.

## 10. PostgreSQL schema (server side)
```text
users(id, account_id CHAR(6) UNIQUE, name, phone, address, points INT DEFAULT 0, created_at)
transactions(id, user_id -> users, waste_type, points, choice 'donate'|'account', kiosk_id, created_at)
pickup_requests(id, user_id -> users, item_type, quantity, note, status
                'pending'|'assigned'|'collected'|'cancelled', kiosk_id, created_at)
kiosks(kiosk_id, location, bin_full BOOL, last_seen)
```
- `account_id`: 6 characters from an unambiguous set (no 0/O, 1/I), generated on signup.
- Adding points happens inside ONE database transaction on the server (row lock or atomic update).

## 11. Backend API used by the kiosk (`core/api_client.py`)
All requests: HTTPS, header `X-Kiosk-Key`, 5 second timeout, JSON.
```text
POST /api/kiosk/login    {account_id}                         -> {valid, display_name}
POST /api/kiosk/deposit  {account_id, waste_type, choice, kiosk_id} -> {ok, points_added, total_points}
POST /api/kiosk/pickup   {account_id, item_type, quantity, kiosk_id} -> {ok, request_id} | {error}
POST /api/kiosk/status   {kiosk_id, bin_full}                 -> {ok}
```
- The website shows live points by reading PostgreSQL through the same backend
  (any real-time push to the website is the backend's job, not the kiosk's).
- "Donate" logs the transaction but credits no points to the user (ask before adding a donation counter).

## 12. Code style
- Type hints on all functions, short comments explaining WHY, not WHAT.
- Small files, small functions (aim under ~40 lines each).
- Use `logging` (not `print`) outside of test scripts.
- Handle errors at boundaries (camera, GPIO, network); never let an exception crash the kiosk.
- Prefer the standard library and already-chosen packages. Ask before adding a dependency.

## 13. Phases (in order)
0. Pi setup, hello-world PySide6 window, camera opens
1. Train YOLOv8n on Colab, test `best.pt` on the Pi (target mAP50 >= 0.80)
2. Export to NCNN, `detector.py`, FPS test (>= 5 FPS, stable 5 min)
3. UI skeleton + state machine (no AI, no hardware), including Login choice, Main menu and pickup screens
4. Backend API connection (`api_client.py`) against the PostgreSQL-backed API, incl. offline test
5. Login: QR scan + Enter-ID keypad, with lockout after 3 wrong tries
6. Waste detection inside the drop flow
7. Ultrasonic sensor + LEDs
8. Servo flap (only after phases 1-7 pass)
9. Points, Donate/Redeem, Thank You (check on website)
10. Big e-waste pickup request flow (end to end, check request in database)
11. Auto-start (systemd), fullscreen kiosk, logging, watchdog, soak test

Each phase ends with a test run ON the Pi. Do not skip or reorder phases.

## 14. Current status
> Update this section after each phase.

- Current phase: **1 - Validate the existing classifier on the Pi**
- Last passed phase: **0 - Pi setup**
- Open questions: what "Donate" does with points; backend API hosting and API key setup

## 15. How to respond to a phase request
For the current phase only, provide:
1. Files to create or change
2. Complete code for each file
3. Exact commands to run on the Pi
4. A short pass/fail test checklist

Then wait for me to confirm before moving on.

## Existing user decisions and model safeguard
- The current preserved trained model is the approved 10-class classifier at `models/best.pt`.
  Do not delete, overwrite, or retrain it unless the user explicitly asks.
- The supplied dataset is classification-only. The user chose to proceed without a hand-held
  detection dataset, so keep the current classifier workflow and do not create or train a
  hand-held object detector unless the user changes this decision.
- The classifier is already trained and retained. Phase 1 is to evaluate this model on the Pi;
  report top-1/top-5 accuracy because mAP50 does not apply to classification. The previously
  agreed validation top-1 target is at least 0.80. Do not claim object localization, retrain,
  or replace the checkpoint.
- Only after Phase 1 passes, optimize/export the existing classifier for Pi inference in Phase 2.
- Phase 0 passed on the Pi per the user's confirmation. Continue with Phase 1 only. Do not claim
  another phase passed until its Raspberry Pi checklist has been run and the user confirms it.
