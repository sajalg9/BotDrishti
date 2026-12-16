
import os
import csv
import random
from datasets import load_dataset

# ==========================================
# CONFIGURATION
# ==========================================

DATASET_NAME = "AvinashRicky/CaptchaOCR-500K"

OUTPUT_DIR = "captcha_dataset_100"
IMAGE_DIR = os.path.join(OUTPUT_DIR, "images")

TOTAL_SAMPLES = 100
RANDOM_SEED = 42

# ==========================================
# CREATE OUTPUT FOLDERS
# ==========================================

os.makedirs(IMAGE_DIR, exist_ok=True)

# ==========================================
# LOAD DATASET
# ==========================================

print("Loading CAPTCHA dataset...")

dataset = load_dataset(DATASET_NAME)

train_ds = dataset["train"]

print("Dataset loaded successfully.")
print("Training samples:", len(train_ds))

# ==========================================
# RANDOM SAMPLE SELECTION
# ==========================================

random.seed(RANDOM_SEED)

selected_indices = random.sample(
    range(len(train_ds)),
    TOTAL_SAMPLES
)

print("\nSelected", TOTAL_SAMPLES, "samples.")

# ==========================================
# SAVE CAPTCHA IMAGES AND LABELS
# ==========================================

csv_path = os.path.join(
    OUTPUT_DIR,
    "ground_truth.csv"
)

with open(
    csv_path,
    "w",
    newline="",
    encoding="utf-8"
) as csvfile:

    writer = csv.writer(csvfile)

    writer.writerow([
        "captcha_id",
        "dataset_index",
        "ground_truth",
        "image_filename"
    ])

    for count, dataset_index in enumerate(
        selected_indices,
        start=1
    ):

        sample = train_ds[dataset_index]

        captcha_id = f"captcha_{count:03d}"

        image = sample["image"]
        text = str(sample["text"]).strip()

        image_filename = f"{captcha_id}.jpg"

        image_path = os.path.join(
            IMAGE_DIR,
            image_filename
        )

        # Save image
        image.save(
            image_path,
            format="JPEG"
        )

        # Save corresponding label
        writer.writerow([
            captcha_id,
            dataset_index,
            text,
            image_filename
        ])

        print(
            f"Saved {count}/{TOTAL_SAMPLES}: "
            f"{captcha_id}"
        )

# ==========================================
# COMPLETION
# ==========================================

print("\n================================")
print("DATASET PREPARATION COMPLETED")
print("================================")

print("Total images:", TOTAL_SAMPLES)

print("Image folder:", IMAGE_DIR)

print("Ground truth CSV:", csv_path)

print("\nNext: Verify the saved images and labels.")
