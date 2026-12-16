"""
CAPTCHA Research Stage 2 — controlled LOCAL demonstration only.

This script generates simple random CAPTCHA images, serves a local test page,
lets a human enter the answer, and records results in CSV. It does not access,
solve, or bypass CAPTCHAs on real websites.

Outputs (created beside this script):
  captcha_test_output/   generated CAPTCHA images
  captcha_results.csv    one row per trial
  captcha_summary.csv    summary metrics
"""

import csv
import random
import string
import time
import uuid
import webbrowser
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs
from io import BytesIO

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    raise SystemExit(
        "\nPillow is missing. In CMD, run:\n"
        "  python -m pip install Pillow\n"
        "Then run this script again.\n"
    )

BASE_DIR = Path(__file__).resolve().parent
IMAGE_DIR = BASE_DIR / "captcha_test_output"
RESULTS_CSV = BASE_DIR / "captcha_results.csv"
SUMMARY_CSV = BASE_DIR / "captcha_summary.csv"
IMAGE_DIR.mkdir(exist_ok=True)

HOST = "127.0.0.1"
PORT = 8765
TRIALS_DEFAULT = 10
CAPTCHA_LENGTH = 5
CHARS = string.ascii_uppercase + string.digits


def make_captcha(text, path):
    """Create a local synthetic CAPTCHA image."""
    width, height = 230, 85
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)

    # Noise lines and dots make each sample slightly different.
    for _ in range(7):
        x1, y1 = random.randint(0, width), random.randint(0, height)
        x2, y2 = random.randint(0, width), random.randint(0, height)
        draw.line((x1, y1, x2, y2), fill=(random.randint(130, 210),) * 3, width=1)
    for _ in range(100):
        x, y = random.randint(0, width - 1), random.randint(0, height - 1)
        shade = random.randint(150, 220)
        draw.point((x, y), fill=(shade, shade, shade))

    try:
        font = ImageFont.truetype("arial.ttf", 36)
    except OSError:
        try:
            font = ImageFont.truetype("DejaVuSans.ttf", 36)
        except OSError:
            font = ImageFont.load_default()

    # Draw characters with small offsets/rotation.
    x = 18
    for char in text:
        layer = Image.new("RGBA", (42, 55), (255, 255, 255, 0))
        layer_draw = ImageDraw.Draw(layer)
        layer_draw.text((5, 4), char, font=font, fill=(25, 25, 25, 255))
        layer = layer.rotate(random.randint(-12, 12), resample=Image.Resampling.BICUBIC, expand=False)
        image.paste(layer, (x, random.randint(10, 20)), layer)
        x += 39

    image.save(path)
    return path


def append_result(row):
    exists = RESULTS_CSV.exists()
    with RESULTS_CSV.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(row.keys()))
        if not exists:
            writer.writeheader()
        writer.writerow(row)


def write_summary(experiment_id):
    rows = []
    if RESULTS_CSV.exists():
        with RESULTS_CSV.open("r", newline="", encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f) if r.get("experiment_id") == experiment_id]

    completed = [r for r in rows if r.get("status") == "completed"]
    correct = sum(r.get("correct") == "True" for r in completed)
    accuracy = (correct / len(completed) * 100) if completed else 0.0
    avg_recognition = (
        sum(float(r["recognition_time_seconds"]) for r in completed) / len(completed)
        if completed else 0.0
    )
    summary = {
        "experiment_id": experiment_id,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "trials_planned": len(rows),
        "trials_completed": len(completed),
        "correct_predictions": correct,
        "accuracy_percent": round(accuracy, 2),
        "average_recognition_time_seconds": round(avg_recognition, 3),
        "results_file": str(RESULTS_CSV.name),
    }
    exists = SUMMARY_CSV.exists()
    with SUMMARY_CSV.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary.keys()))
        if not exists:
            writer.writeheader()
        writer.writerow(summary)
    return summary


class Handler(BaseHTTPRequestHandler):
    current = {}

    def do_GET(self):
        if self.path == "/":
            image_name = self.current.get("image_name", "")
            html = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Local CAPTCHA Research Test</title>
<style>
body{{font-family:Arial,sans-serif;max-width:680px;margin:40px auto;padding:20px;}}
.card{{border:1px solid #ddd;border-radius:12px;padding:24px;}}
img{{display:block;margin:16px 0;border:1px solid #ccc;}}
input,button{{font-size:16px;padding:10px;margin-top:8px;}}
</style></head><body><div class="card">
<h2>Local CAPTCHA Research Test</h2>
<p>This is a locally generated research sample, not a real website CAPTCHA.</p>
<img src="/captcha" alt="Generated test CAPTCHA">
<form method="POST" action="/submit">
<label for="answer">Enter the characters shown:</label><br>
<input id="answer" name="answer" autocomplete="off" maxlength="{CAPTCHA_LENGTH}" required autofocus>
<button type="submit">Check answer</button>
</form><p id="note">Submit your answer manually. The result is recorded in a CSV file.</p>
</div></body></html>"""
            body = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/captcha":
            path = IMAGE_DIR / self.current["image_name"]
            data = path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/submit":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", "0"))
        payload = self.rfile.read(length).decode("utf-8", errors="replace")
        answer = parse_qs(payload).get("answer", [""])[0].strip().upper()
        self.current["submitted_answer"] = answer
        self.current["submitted_at"] = time.perf_counter()
        body = (
            "<!doctype html><html><meta charset='utf-8'><title>Answer recorded</title>"
            "<body style='font-family:Arial;max-width:600px;margin:40px auto'>"
            "<h2>Answer submitted</h2><p>Your entry has been received by the local test page.</p>"
            "<p>Return to the command window for the next trial.</p>"
            "<p>You may close this tab when the experiment finishes.</p></body></html>"
        ).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        # Keep the CMD output readable.
        return


def main():
    print("\n=== Local CAPTCHA Research — Stage 2 ===")
    print("Scope: local synthetic CAPTCHA samples only; no real websites are accessed.\n")
    raw = input(f"Number of trials (press Enter for {TRIALS_DEFAULT}): ").strip()
    try:
        n_trials = max(1, min(100, int(raw))) if raw else TRIALS_DEFAULT
    except ValueError:
        print("Invalid number; using default:", TRIALS_DEFAULT)
        n_trials = TRIALS_DEFAULT

    experiment_id = "CAPTCHA-" + datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]
    server = HTTPServer((HOST, PORT), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://{HOST}:{PORT}/"

    print(f"Experiment ID: {experiment_id}")
    print(f"Local test page: {url}")
    print(f"Trial results: {RESULTS_CSV}")
    print(f"Summary results: {SUMMARY_CSV}\n")

    try:
        for trial in range(1, n_trials + 1):
            truth = "".join(random.choice(CHARS) for _ in range(CAPTCHA_LENGTH))
            image_name = f"{experiment_id}_trial_{trial:03d}.png"
            image_path = make_captcha(truth, IMAGE_DIR / image_name)

            Handler.current = {
                "truth": truth,
                "image_name": image_name,
                "submitted_answer": None,
                "submitted_at": None,
            }
            print(f"Trial {trial}/{n_trials}: CAPTCHA image saved: {image_path}")
            print("The browser will open. Enter the characters manually and submit.")

            start = time.perf_counter()
            opened = webbrowser.open(url)
            if not opened:
                print("If the browser did not open, open this URL manually:", url)

            while Handler.current["submitted_answer"] is None:
                time.sleep(0.2)
            end = Handler.current["submitted_at"] or time.perf_counter()
            submitted = Handler.current["submitted_answer"]
            elapsed = max(0.0, end - start)
            is_correct = submitted == truth

            row = {
                "experiment_id": experiment_id,
                "trial": trial,
                "timestamp": datetime.now().isoformat(timespec="seconds"),
                "screenshot": image_name,
                "expected_answer": truth,
                "prediction": submitted,
                "correct": is_correct,
                "status": "completed",
                "recognition_time_seconds": round(elapsed, 3),
                "total_trial_time_seconds": round(elapsed, 3),
            }
            append_result(row)
            print(f"Recorded: {'CORRECT' if is_correct else 'INCORRECT'} | elapsed={elapsed:.2f}s\n")

        summary = write_summary(experiment_id)
        print("=== Experiment complete ===")
        print(f"Trials completed: {summary['trials_completed']}")
        print(f"Correct: {summary['correct_predictions']}")
        print(f"Accuracy: {summary['accuracy_percent']}%")
        print(f"Average time: {summary['average_recognition_time_seconds']} seconds")
        print(f"Detailed CSV: {RESULTS_CSV}")
        print(f"Summary CSV: {SUMMARY_CSV}")
        print(f"Images folder: {IMAGE_DIR}")
    except KeyboardInterrupt:
        print("\nExperiment stopped by user. Completed trial rows remain in the CSV.")
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
