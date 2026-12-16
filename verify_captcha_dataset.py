
import os
import csv
from collections import Counter

# ==========================================
# CONFIGURATION
# ==========================================

DATASET_DIR = "captcha_dataset_100"
IMAGE_DIR = os.path.join(DATASET_DIR, "images")

CSV_PATH = os.path.join(
    DATASET_DIR,
    "ground_truth.csv"
)

# ==========================================
# CHECK IMAGE FILES
# ==========================================

print("\n========== IMAGE CHECK ==========")

image_files = [
    f for f in os.listdir(IMAGE_DIR)
    if f.lower().endswith((".jpg", ".jpeg", ".png"))
]

print("Total images:", len(image_files))

# ==========================================
# READ GROUND TRUTH
# ==========================================

print("\n========== CSV CHECK ==========")

with open(
    CSV_PATH,
    "r",
    encoding="utf-8"
) as file:

    reader = csv.DictReader(file)

    rows = list(reader)

print("Total CSV records:", len(rows))

# ==========================================
# CHECK IMAGE-LABEL MATCHING
# ==========================================

print("\n========== MATCHING CHECK ==========")

missing_images = []

for row in rows:

    image_path = os.path.join(
        IMAGE_DIR,
        row["image_filename"]
    )

    if not os.path.exists(image_path):
        missing_images.append(
            row["image_filename"]
        )

print("Missing images:", len(missing_images))

# ==========================================
# CHECK LABEL FORMAT
# ==========================================

print("\n========== LABEL CHECK ==========")

invalid_labels = []

for row in rows:

    label = row["ground_truth"]

    if not label.isalnum():

        invalid_labels.append(
            row["captcha_id"]
        )

print("Invalid labels:", len(invalid_labels))

# ==========================================
# CHECK DUPLICATE LABELS
# ==========================================

print("\n========== DUPLICATE LABEL CHECK ==========")

labels = [
    row["ground_truth"]
    for row in rows
]

label_counts = Counter(labels)

duplicate_labels = {
    label: count
    for label, count in label_counts.items()
    if count > 1
}

print("Duplicate label sequences:", len(duplicate_labels))

# ==========================================
# FINAL SUMMARY
# ==========================================

print("\n========== FINAL SUMMARY ==========")

if (
    len(image_files) == 100
    and len(rows) == 100
    and len(missing_images) == 0
    and len(invalid_labels) == 0
):

    print("DATASET STRUCTURE: VALID")

else:

    print("DATASET STRUCTURE: NEEDS CHECKING")

print("\nVerification completed.")
