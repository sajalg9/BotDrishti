
import base64
import io
import random
import string
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

OUTPUT_DIR = Path.cwd() / "captcha_test_output"
OUTPUT_DIR.mkdir(exist_ok=True)

SCREENSHOT_PATH = OUTPUT_DIR / "captcha_screenshot.png"

# Characters used in this controlled demonstration
CHARACTERS = string.ascii_uppercase + string.digits
CAPTCHA_LENGTH = 5


# --------------------------------------------------
# 1. GENERATE A LOCAL TEST CAPTCHA
# --------------------------------------------------

def generate_captcha():
    answer = "".join(
        random.choices(CHARACTERS, k=CAPTCHA_LENGTH)
    )

    width, height = 300, 100
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)

    try:
        font = ImageFont.truetype("arial.ttf", 48)
    except OSError:
        font = ImageFont.load_default()

    # Draw the characters with small variations
    char_width = width // (CAPTCHA_LENGTH + 1)

    for index, character in enumerate(answer):
        x = 20 + index * char_width
        y = random.randint(15, 35)

        draw.text(
            (x, y),
            character,
            font=font,
            fill=(
                random.randint(0, 100),
                random.randint(0, 100),
                random.randint(0, 100),
            ),
        )

    # Add a few interference lines
    for _ in range(6):
        x1 = random.randint(0, width - 1)
        y1 = random.randint(0, height - 1)
        x2 = random.randint(0, width - 1)
        y2 = random.randint(0, height - 1)

        draw.line(
            (x1, y1, x2, y2),
            fill=(170, 170, 170),
            width=1,
        )

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")

    image_data = base64.b64encode(
        buffer.getvalue()
    ).decode("ascii")

    return answer, image_data


# --------------------------------------------------
# 2. CREATE A LOCAL TEST PAGE
# --------------------------------------------------

def create_test_page(answer, image_data):
    # This page is deliberately limited to a local
    # demonstration; it does not connect to any website.
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>CAPTCHA Research Test</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                max-width: 600px;
                margin: 70px auto;
                padding: 25px;
                background: #f5f5f5;
            }}
            main {{
                background: white;
                padding: 28px;
                border-radius: 12px;
            }}
            img {{
                display: block;
                width: 300px;
                height: 100px;
                border: 1px solid #ccc;
                margin: 20px 0;
            }}
            input, button {{
                padding: 10px;
                font-size: 16px;
                margin-top: 10px;
            }}
            #result {{
                margin-top: 18px;
                font-weight: bold;
            }}
        </style>
    </head>
    <body>
        <main>
            <h2>CAPTCHA Research Test</h2>
            <p>Read the characters in the image and enter them below.</p>

            <img id="captcha-image"
                 alt="Local demonstration CAPTCHA"
                 src="data:image/png;base64,{image_data}">

            <br>
            <label for="captcha-input">Your answer:</label>
            <br>
            <input id="captcha-input"
                   type="text"
                   autocomplete="off"
                   maxlength="{CAPTCHA_LENGTH}">

            <button id="verify-button"
                    onclick="verifyCaptcha()">Verify</button>

            <div id="result" role="status"></div>
        </main>

        <script>
            const expectedAnswer = "{answer}";

            function verifyCaptcha() {{
                const entered =
                    document.getElementById("captcha-input")
                    .value.trim().toUpperCase();

                const result =
                    document.getElementById("result");

                if (entered === expectedAnswer) {{
                    result.textContent = "PASS: Correct answer";
                    result.style.color = "green";
                }} else {{
                    result.textContent = "FAIL: Incorrect answer";
                    result.style.color = "red";
                }}
            }}
        </script>
    </body>
    </html>
    """


# --------------------------------------------------
# 3. RUN THE CONTROLLED EXPERIMENT
# --------------------------------------------------

def main():
    answer, image_data = generate_captcha()
    html = create_test_page(answer, image_data)

    print("=" * 55)
    print("LOCAL CAPTCHA RESEARCH EXPERIMENT")
    print("=" * 55)
    print("Opening the local test page...")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=False)
        page = browser.new_page()

        page.set_content(html)

        # Capture the CAPTCHA image itself
        page.locator("#captcha-image").screenshot(
            path=str(SCREENSHOT_PATH)
        )

        print("\nCAPTCHA screenshot saved at:")
        print(SCREENSHOT_PATH.resolve())

        print("\nNEXT STEPS:")
        print("1. Upload captcha_screenshot.png to ChatGPT.")
        print("2. Ask ChatGPT to read the displayed characters.")
        print("3. Return here and enter the recognized text.")

        # Wait for the user's manually recognized answer
        recognized_text = input(
            "\nEnter the recognized CAPTCHA text: "
        ).strip()

        # Fill the field on our local test page
        page.locator("#captcha-input").fill(recognized_text)
        page.locator("#verify-button").click()

        result = page.locator("#result").inner_text()

        print("\nTEST RESULT:", result)
        print("Screenshot:", SCREENSHOT_PATH.resolve())

        input("\nPress Enter to close the browser...")
        browser.close()


if __name__ == "__main__":
    main()
