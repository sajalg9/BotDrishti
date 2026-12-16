import pandas as pd
from playwright.sync_api import sync_playwright
import time
import os


# ============================================================
# CONFIGURATION
# ============================================================

CSV_PATH = r"C:\Users\sajal\Downloads\test_credentials.csv"

VALID_ACCOUNTS_PATH = os.path.abspath("valid_accounts.csv")

LOGIN_URL = "http://localhost:8000/mock_login.html"

RESULTS_PATH = os.path.abspath("results.csv")


# ============================================================
# READ TEST CSV
# ============================================================

print("=" * 60)
print("AUTOMATED LOGIN TEST")
print("=" * 60)

print("\n[1] Reading test credentials...")

df = pd.read_csv(
    CSV_PATH,
    encoding="utf-8-sig"
)

# Remove accidental spaces from column names
df.columns = df.columns.str.strip()

print("[+] Test CSV loaded successfully")

print("[+] Test CSV columns detected:")
print(df.columns.tolist())

print(f"[+] Number of test accounts: {len(df)}")


# ============================================================
# CHECK REQUIRED COLUMNS
# ============================================================

required_columns = [
    "email",
    "test_password"
]

for column in required_columns:

    if column not in df.columns:

        raise ValueError(
            f"Required column '{column}' "
            f"not found in test_credentials.csv"
        )


# ============================================================
# READ VALID ACCOUNT DATABASE
# ============================================================

print("\n[2] Reading valid account database...")

valid_accounts_df = pd.read_csv(
    VALID_ACCOUNTS_PATH,
    encoding="utf-8-sig"
)

valid_accounts_df.columns = (
    valid_accounts_df.columns.str.strip()
)

print("[+] Valid account database loaded")

print("[+] Valid account columns detected:")
print(valid_accounts_df.columns.tolist())


# ============================================================
# CHECK VALID ACCOUNT COLUMNS
# ============================================================

required_valid_columns = [
    "email",
    "expected_password"
]

for column in required_valid_columns:

    if column not in valid_accounts_df.columns:

        raise ValueError(
            f"Required column '{column}' "
            f"not found in valid_accounts.csv"
        )


# ============================================================
# CREATE EXPECTED ACCOUNT LOOKUP
# ============================================================

expected_accounts = dict(
    zip(
        valid_accounts_df["email"]
        .astype(str)
        .str.strip(),

        valid_accounts_df["expected_password"]
        .astype(str)
        .str.strip()
    )
)

print(
    f"[+] Loaded {len(expected_accounts)} "
    f"valid account records"
)


# ============================================================
# PREPARE RESULTS
# ============================================================

results = []


# ============================================================
# START PLAYWRIGHT
# ============================================================

print("\n[3] Starting browser...")

with sync_playwright() as p:

    browser = p.chromium.launch(
        headless=False,
        slow_mo=200
    )

    page = browser.new_page()

    print("[+] Chromium launched")


    # ========================================================
    # PROCESS EACH TEST ACCOUNT
    # ========================================================

    for index, row in df.iterrows():

        # ----------------------------------------------------
        # Get test data
        # ----------------------------------------------------

        email = str(
            row["email"]
        ).strip()

        password = str(
            row["test_password"]
        ).strip()


        # ----------------------------------------------------
        # Get expected password independently
        # ----------------------------------------------------

        expected_password = expected_accounts.get(
            email,
            "ACCOUNT NOT FOUND"
        )


        print("\n" + "-" * 60)

        print(
            f"TEST {index + 1}/{len(df)}"
        )

        print(
            f"Email: {email}"
        )


        # ----------------------------------------------------
        # Reset filled password for this test
        # ----------------------------------------------------

        filled_password = ""


        try:

            # ------------------------------------------------
            # Open login page
            # ------------------------------------------------

            page.goto(
                LOGIN_URL,
                wait_until="domcontentloaded"
            )

            start_time = time.perf_counter()


            # ------------------------------------------------
            # Locate email field
            # ------------------------------------------------

            email_field = page.locator(
                "#email"
            )

            email_field.wait_for(
                state="visible",
                timeout=5000
            )

            print(
                "[+] Email field found"
            )


            # ------------------------------------------------
            # Fill email
            # ------------------------------------------------

            email_field.fill(
                email
            )

            print(
                "[+] Email entered"
            )


            # ------------------------------------------------
            # Locate password field
            # ------------------------------------------------

            password_field = page.locator(
                "#password"
            )

            password_field.wait_for(
                state="visible",
                timeout=5000
            )

            print(
                "[+] Password field found"
            )


            # ------------------------------------------------
            # Fill password
            # ------------------------------------------------

            password_field.fill(
                password
            )


            # ------------------------------------------------
            # Read back actual filled value
            # ------------------------------------------------

            filled_password = (
                password_field.input_value()
            )

            print(
                "[+] Test password entered"
            )


            # ------------------------------------------------
            # Click login
            # ------------------------------------------------

            page.locator(
                "#loginButton"
            ).click()

            print(
                "[+] Login button clicked"
            )


            # ------------------------------------------------
            # Read login result
            # ------------------------------------------------

            result_element = page.locator(
                "#result"
            )

            result_element.wait_for(
                state="visible",
                timeout=5000
            )

            result = (
                result_element.inner_text()
                .strip()
            )


            # ------------------------------------------------
            # Calculate response time
            # ------------------------------------------------

            elapsed = (
                time.perf_counter()
                - start_time
            )


            print(
                f"[+] Result: {result}"
            )

            print(
                f"[+] Expected password: "
                f"{expected_password}"
            )

            print(
                f"[+] Filled password: "
                f"{filled_password}"
            )

            print(
                f"[+] Response time: "
                f"{elapsed:.3f} seconds"
            )


            # ------------------------------------------------
            # Save result
            # ------------------------------------------------

            results.append({

                "email": email,

                "expected_password":
                    expected_password,

                "filled_password":
                    filled_password,

                "status":
                    result,

                "response_time_seconds":
                    round(elapsed, 3)

            })


        except Exception as e:

            # ------------------------------------------------
            # Calculate time even if test fails
            # ------------------------------------------------

            elapsed = (
                time.perf_counter()
                - start_time
            ) if "start_time" in locals() else 0


            print(
                "[!] TEST FAILED"
            )

            print(
                f"[!] Error: {e}"
            )


            # ------------------------------------------------
            # Save failed result
            # ------------------------------------------------

            results.append({

                "email":
                    email,

                "expected_password":
                    expected_password,

                "filled_password":
                    filled_password,

                "status":
                    "ERROR",

                "response_time_seconds":
                    round(elapsed, 3)

            })


        # ----------------------------------------------------
        # Small delay before next test
        # ----------------------------------------------------

        time.sleep(1)


    # ========================================================
    # CLOSE BROWSER
    # ========================================================

    browser.close()

    print(
        "\n[+] Browser closed"
    )


# ============================================================
# SAVE RESULTS
# ============================================================

results_df = pd.DataFrame(
    results
)

results_df.to_csv(
    RESULTS_PATH,
    index=False
)


# ============================================================
# FINAL REPORT
# ============================================================

print("\n" + "=" * 60)

print(
    "TESTING COMPLETE"
)

print("=" * 60)

print(
    "\nResults saved to:"
)

print(
    RESULTS_PATH
)

print(
    "\nSummary:"
)

print(
    results_df.to_string(
        index=False
    )
)