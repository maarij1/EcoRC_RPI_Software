# EcoRC Phase 1 - Local Classification Training Prompt

Use this prompt to continue Phase 1 with the supplied dataset:

> Train the EcoRC e-waste image classifier using the supplied
> `dataset/archive.zip` on the user's Windows PC. The active PyTorch build is
> CPU-only, so keep training on CPU; the kiosk runtime targets Raspberry Pi 5.
>
> The archive is an image-folder classification dataset with `train`, `val`, and
> `test` splits, 10 classes, and no bounding-box labels. Do not convert it into
> object-detection data or claim that this model localizes objects. The user
> approved using all folder names as classes:
> Battery, Keyboard, Microwave, Mobile, Mouse, PCB, Player, Printer, Television,
> and Washing Machine.
>
> Keep class names and folder names identical. Validate that all three splits
> contain the same 10 class folders. Train `YOLO("yolov8n-cls.pt")` on CPU with
> 50-100 epochs, batch size 16, and image size 224 unless a measured PC resource
> constraint requires a documented adjustment.
>
> Report validation top-1 and top-5 accuracy. Detection mAP50 is not applicable
> to this classification task; use validation top-1 accuracy >= 0.80 as the
> acceptance target. Save `best.pt` and provide steps to copy it to `models/`
> on the Pi.
>
> `training/test_model.py` must evaluate validation and test accuracy, print
> class and confidence predictions for test images, and show live camera
> predictions on the Pi. Do not claim Phase 1 passed until the dataset target
> and real-object camera checks pass.
>
> Do not start Phase 2 or export to NCNN until the user confirms
> "Phase 1 passed".
