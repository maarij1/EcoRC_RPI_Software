# EcoRC Kiosk Progress

Last updated: 2026-11-27

Use this file to record implementation progress and test results. A phase is
complete only after its required checks have passed on the Raspberry Pi and the
user confirms: `Phase N passed`.

## Current status

- Current development phase: Phase 11 - Auto-start and operational safeguards
- Overall status: Phase 0 was confirmed passed. Phase 1 Windows metrics meet the agreed classifier target; all Raspberry Pi testing is deferred until the user says the app is complete.
- Confirmed on the Raspberry Pi: Phase 0 camera and fullscreen UI checks passed (user-reported).
- Next step: Any Linux user can clone the repository into their home directory, install the runtime dependencies, configure their ignored kiosk environment file, and run the app on the Raspberry Pi.

## Phase tracker

| Phase | Scope | Status | Notes |
|---|---|---|---|
| 0 | Pi setup and basic UI/camera checks | Passed | User confirmed the Pi camera and fullscreen UI checks passed. |
| 1 | Validate the existing e-waste classifier | Windows evaluation complete; Pi test deferred | Validation/test top-1/top-5: 0.9667/1.0000 and 0.9333/1.0000. mAP50 does not apply. |
| 2 | Optimize the model for Pi 5 | Built; Pi test deferred | NCNN export created; classifier wrapper and five-minute FPS test added. |
| 3 | UI skeleton and state machine | Built; tests deferred | Qt Widgets screens and one state enum added; login, hardware, AI, and backend actions remain placeholders. |
| 4 | Backend REST API client | Built; tests deferred | HTTPS-only API client uses the specified routes, server-calculated points, and environment-provided URL/key. |
| 5 | Login: QR scan and Enter-ID keypad | Built; Pi test deferred | QR and keypad use the same backend login; three-failure lockout and masked greeting implemented. |
| 6 | Waste classification in the drop flow | Built; Pi test deferred | Uses the retained NCNN classifier and consecutive-frame gate; classifies the full frame, not localized objects. |
| 7 | Ultrasonic sensor and LEDs | Built; Pi test deferred | HC-SR04 readings use a median and retry once; bin-full state is reported through the API. LED pin 17 is configured active-high. |
| 8 | Servo flap | Built; Pi test deferred | Configured angular servo closes at startup/reset and after a 15-second drop window. |
| 9 | Points, donate/redeem, and thank-you flow | Built; Pi test deferred | Backend determines points; donate/account choice, thank-you message, and account QR are wired. |
| 10 | Big e-waste pickup request | Built; Pi test deferred | Item and quantity submit through the API; no profile address or phone is shown. |
| 11 | Auto-start, logging, watchdog, and soak test | Built; Pi install/soak deferred | Rotating file/console logging, state watchdog, and systemd user unit added. |

## Work recorded so far

- Added the initial project configuration, including camera, UI, detection,
  sensor, servo, and Firebase settings.
- Listed the project's Python dependencies in `requirements.txt`.
- Added the Phase 0 PySide6 fullscreen hello window in `main.py`.
- Added an on-Pi OpenCV camera smoke test in `tests/test_phase0_camera.py`.
- Added project directories for the planned application components.
- Added ignore rules for the virtual environment, Python cache files, Firebase
  service-account JSON, logs, and model files.
- Python syntax compilation passed locally with Python 3.12.4; this does not
  verify Raspberry Pi dependencies, display, or camera hardware.
- Pylance reports no syntax errors in `main.py`, `config.py`, or
  `tests/test_phase0_camera.py`.
- On Windows, `tests/test_phase0_camera.py` returned a 1280x720 frame. `main.py`
  exited without a terminal error; touchscreen visibility and cursor behavior
  were not confirmed on the Raspberry Pi.
- The Phase 0 window now leaves the mouse cursor visible.
- Saved a Phase 1 training prompt in `TRAINING_PROMPT.md`.
- The initial object-detection training scaffold was replaced after inspecting
  the supplied archive and confirming the classification approach.
- The supplied archive has 3,000 JPEGs across 10 classes, with 240 train,
  30 validation, and 30 test images per class. It has no bounding-box labels.
- User approved a YOLOv8n image classifier using all 10 folder names. Config,
  local CPU training, and Pi evaluation now follow classification metrics; mAP50
  does not apply.
- Dataset validation passed against a temporary extraction of the archive.
- The PC has PyTorch 2.15.0+cpu with CUDA unavailable; user approved CPU training.
- Existing points values still describe the previous six classes; the user must
  set rewards for the 10 classifier classes before the points phase.
- Local CPU training completed; live Pi evaluation has not run yet.
- The first training epoch completed in about 128 seconds with validation top-1 accuracy 0.8367 and top-5 accuracy 1.0; the completed run's final evaluation is recorded below.
- The full 80-epoch CPU run completed successfully. The best checkpoint scored validation top-1/top-5 of 0.9667/1.0000 and held-out test top-1/top-5 of 0.9333/1.0000.
- Copied the verified best checkpoint to `models/best.pt` for subsequent Raspberry Pi optimization and testing.
- Fixed `training/test_model.py` to pass image paths from nested class folders to Ultralytics for per-image predictions. Focused tests pass, and the trained model successfully predicted from sample nested test images.
- Per user request, removed the optional hand-held detector workflow and restored live camera classification in `training/test_model.py`. Without hand-held/box-labeled data, this classifies the full camera frame and may assign a waste class to background.
- Added root `AGENTS.md` from the supplied project guidance. It starts at Phase 0 and records the existing user decision to preserve and continue using `models/best.pt` without requiring a hand-held dataset.
- Updated `.gitignore` so the approved `models/best.pt` checkpoint is not ignored.
- On Windows, `tests/test_phase0_camera.py` returned a 1280x720 frame; Phase 0 files compiled and PySide6 6.12.0 is installed. These checks do not replace the required Raspberry Pi 5 test.
- Verified `models/best.pt` still matches the original training checkpoint SHA-256; it was not overwritten or retrained.
- User requested Windows development with Raspberry Pi 5 tests deferred until the entire app is complete. `AGENTS.md` is intentionally unchanged.
- Exported `models/best.pt` to `models/best_ncnn_model` on Windows. The source checkpoint hash is unchanged. Added `core/classifier.py`, `training/export_ncnn.py`, and `tests/test_phase2_fps.py`; no tests or Pi benchmarks were run.
- Added the Phase 3 Qt Widgets navigation skeleton and `KioskState` enum. It includes Start/instructions, login-choice placeholders, main-menu preview, drop placeholder, pickup selection/quantity confirmation, and explicit unavailable-action messaging. No authentication, pickup submission, hardware, or camera integration was faked.
- Added the Phase 4 HTTPS backend client for login, deposit, pickup, and bin status. The API key and base URL are read from environment variables; direct database access is not used. Removed the obsolete Firebase dependency/configuration from the active stack. No API requests or tests were run.
- Integrated QR scanning and the account-ID keypad with the backend login flow, including a 30-second lockout after three failed IDs and a masked greeting. Added Phase 6 class selection and camera classification using the retained NCNN model. The UI explicitly notes that classification covers the full frame and does not localize the item. No camera, API, or Raspberry Pi tests were run.
- Added Phase 7 HC-SR04 median sampling/retry, configured active-high inner LED control on BCM 17, and backend bin-status reporting. Added Phase 8 servo control with configured angles/pulse widths and a timed flap window. No GPIO was exercised.
- Added Phase 9 Donate/Add to Account submission using backend-calculated reward results and a thank-you account QR. Added Phase 10 pickup API submission with quantity selection and address-missing guidance. No API requests were made.
- Added rotating log files, a three-second error return, and a 60-second state watchdog. Pi service installation and all Raspberry Pi checks remain deferred.
- Added `deploy/systemd/ecorc-kiosk.service` as an optional user service, using `%h/EcoRC_RPI_Software` for the default clone directory and virtual environment. It starts with the graphical session without requiring a separate data mount. No service was installed or run on Windows.
- Pylance syntax checks found no syntax errors in the changed Python files. Its selected environment could not resolve PySide6, OpenCV, or gpiozero imports; no package installs, app runs, or hardware/API tests were performed.
- Added `README.md` with GitHub-versus-direct-copy guidance, Pi setup and systemd commands, hardware wiring notes, and an explicit no-training-on-Pi policy. Updated `.gitignore` to omit secrets and training artifacts while retaining the approved model artifacts.
- The deployment guide and user service were previously configured for a dedicated partition at `/mnt/ecorc-data`.
- Completed a pre-Pi source/deployment review. Capped PySide6 below 6.8.1 so pip selects an ARM64 wheel compatible with Raspberry Pi OS Bookworm, and documented creating the git-ignored secrets directory before writing the environment file.
- Per the user's decision, removed the separate-partition requirement. The project, model, virtual environment, secrets, and logs use the existing SD-card filesystem.
- Simplified the setup guide for any authorized user: clone the GitHub repository, install dependencies, configure the user's API secret, then run `python main.py`. The optional systemd unit follows the default repository clone directory.
- Inspected `dataset/archive.zip`: it contains 3,000 JPEGs in 10 class folders
  (240 train, 30 validation, and 30 test images per class), with no annotation
  or metadata files. This is image classification data, not YOLO detection data.
- User confirmed Phase 0 passed on the Raspberry Pi on 2026-11-27. Phase 1 is now active and will validate the retained classifier on the Pi without retraining.

## Progress log

| Date | Phase | Work or test result | Outcome |
|---|---|---|---|
| 2026-11-24 | 0 | Recorded the existing project files and current status. | Phase 0 remains in progress; Pi tests are pending. |
| 2026-11-24 | 0 | Compiled `main.py`, `config.py`, and `tests/test_phase0_camera.py` on Windows with Python 3.12.4. | Syntax passed; Pi dependency and hardware checks remain pending. |
| 2026-11-24 | 0 | Removed the explicit blank-cursor override from the kiosk window. | Cursor should remain visible; Raspberry Pi UI confirmation is pending. |
| 2026-11-24 | 1 | Saved a reusable dataset/training prompt in `TRAINING_PROMPT.md`. | Phase 1 training is pending dataset delivery and Phase 0 confirmation. |
| 2026-11-24 | 0 | Re-ran Python compilation and Pylance syntax checks for the Phase 0 Python files. | All syntax checks passed locally; Raspberry Pi UI, dependency, and camera tests remain pending. |
| 2026-11-24 | 0 | On Windows, ran the camera check and launched `main.py`. | Camera returned 1280x720; app exited without a terminal error. Raspberry Pi touchscreen and cursor checks remain pending. |
| 2026-11-24 | 1 | Added the initial detector training scaffold and inspected `dataset/archive.zip`. | Found a 10-class image-folder classification dataset without bounding boxes. |
| 2026-11-24 | 1 | User selected classification and approved all 10 folder names as model classes. | Training pipeline is being adapted; point values for the new classes remain for Phase 9. |
| 2026-11-24 | 1 | Updated `config.py`, training/evaluation scripts, and prompt for image classification; validated a temporary extraction of the archive. | Script and dataset checks passed; Colab training and Pi inference remain pending. |
| 2026-11-24 | 1 | Recompiled classification scripts, ran CLI help, and confirmed the detection YAML was removed. | Checks passed; no training was run on Windows. Colab GPU training remains pending. |
| 2026-11-24 | 1 | User requested direct PC training and approved CPU after the active PyTorch environment was confirmed CPU-only. | Trainer and prompt now target local CPU; extraction and training are pending. |
| 2026-11-24 | 1 | Extracted the supplied archive and started 80-epoch CPU training at image size 224 and batch size 16. | Completed all 80 epochs. Best validation top-1/top-5: 0.9667/1.0000; held-out test top-1/top-5: 0.9333/1.0000. |
| 2026-11-24 | 1 | Copied `best.pt` to `models/best.pt` and verified the SHA-256 hash matches the training checkpoint. | Model is staged for Raspberry Pi 5 optimization; live Pi/camera evaluation remains pending. |
| 2026-11-25 | 1 | Fixed per-image test predictions for the dataset's nested class folders; added focused tests for recursive discovery and empty input. | Both unit tests and Python compilation passed; actual model inference succeeded on sample test images. |

| 2026-11-25 | 1 | Removed the hand-held detector scaffolding at the user's request and restored classifier live-camera preview. | Classifier tests and Python compilation pass. Live camera classification is available, but may classify background because no hand-localization data is used. |

| 2026-11-27 | 0 | Added the supplied project `AGENTS.md`, retained `models/best.pt`, and ran local Phase 0 checks. | Windows camera returned 1280x720; Phase 0 syntax and PySide6 checks passed; model hash matches its training checkpoint. Raspberry Pi validation is still required. |
| 2026-11-27 | 0 | User confirmed the Raspberry Pi camera and fullscreen UI checks passed. | Phase 0 passed; proceed to Phase 1 only. |
| 2026-11-27 | 2 | Began Windows development of the NCNN classifier runtime while deferring Pi tests until app completion. Exported the existing classifier and added the classifier wrapper and five-minute FPS check. | Export succeeded; original `best.pt` hash unchanged. Runtime, FPS, and all other tests intentionally not run per user instruction. |
| 2026-11-27 | 3 | Built the Qt Widgets screen flow and single `KioskState` enum on Windows. | UI skeleton added; no tests run per user instruction. Continue in phase order and defer Pi testing until app completion. |
| 2026-11-27 | 4 | Added the HTTPS backend REST client and environment-based API configuration. | API calls are implemented from the supplied contract; no requests/tests run because all testing is deferred until completion. |
| 2026-11-27 | 5-6 | Implemented QR/ID login and connected the NCNN classifier to the drop flow on Windows. | Syntax checks passed; Pylance could not resolve PySide6/OpenCV in its selected environment. No camera, API, or Raspberry Pi tests were run; classifier remains full-frame. |
| 2026-11-27 | 11 | Added the Pi installation README and deployment guidance; ignored local secrets and training outputs for GitHub publishing. | Documentation added. No Pi install or runtime tests were run. |
| 2026-11-27 | 11 | Changed the deployment location to a dedicated UUID-mounted partition at `/mnt/ecorc-data` and updated the systemd unit and Pi setup instructions. | Path references are consistent in the guide and service. No Pi install or runtime tests were run. |
| 2026-11-28 | 11 | Reviewed deployment and source files before Pi setup; constrained PySide6 for Bookworm ARM64 compatibility and added the missing secrets-directory creation step. | Static checks and focused model utility tests passed. Camera, GPIO, API, and systemd tests remain for the Pi. |
| 2026-11-28 | 11 | Reverted the deployment to the existing SD-card filesystem; removed the fstab, mount, and mount-condition requirements. | The README and systemd user unit use the default clone directory under the current Linux user's home. Pi installation and runtime tests remain pending. |
| 2026-11-28 | 11 | Simplified installation for any authorized user: clone the repository, install requirements, configure the API secret, and run the application. | README and optional systemd service now use the repository's default `EcoRC_RPI_Software` clone folder. |

## Updating this file

After each work session, add a dated entry describing what changed and what was
tested. Keep the phase status as **In progress** until the required Pi checks
pass and the user confirms the phase. Then mark it **Passed** before beginning
the next phase.
