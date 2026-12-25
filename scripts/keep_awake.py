"""Keep the Streamlit Community Cloud dashboard awake.

Free Community Cloud apps go to sleep after 12 hours without visitors. A plain HTTP request does
not count, so this script opens the app in a real headless browser. If the app is asleep, it
clicks the wake-up button. The run is green only when the dashboard itself is on the screen, not
just because the button is missing. Run by .github/workflows/keep_awake.yml every 6 hours.

Usage:
    python scripts/keep_awake.py [url]
"""
import sys
import time

from playwright.sync_api import Error, sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "https://conflict-news-radar.streamlit.app"
WAKE_BUTTON = "Yes, get this app back up!"
READY_TEXT = "Conflict News Radar"   # the title at the top of the dashboard
MAX_WAIT = 240                       # seconds; waking up usually takes about a minute
STAY = 20                            # seconds; stay a moment, so the visit counts as traffic


def dashboard_visible(page):
    """True when the dashboard title is on the screen (the app runs inside a frame)."""
    for frame in page.frames:
        try:
            if frame.get_by_role("heading", name=READY_TEXT).first.is_visible():
                return True
        except Error:
            pass                     # the frame is still loading
    return False


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(URL, wait_until="domcontentloaded", timeout=60_000)

        start = time.monotonic()
        was_asleep = False
        ready = False
        while time.monotonic() - start < MAX_WAIT:
            button = page.get_by_role("button", name=WAKE_BUTTON)
            if not was_asleep and button.count() > 0:
                print(f"Asleep -> clicking '{WAKE_BUTTON}'")
                button.first.click()
                was_asleep = True
            if dashboard_visible(page):
                ready = True
                break
            page.wait_for_timeout(2_000)

        seconds = round(time.monotonic() - start)
        if ready:
            page.wait_for_timeout(STAY * 1_000)
        browser.close()

    if not ready:
        print(f"{URL}: the dashboard did not appear within {MAX_WAIT} seconds")
        sys.exit(1)
    print(f"{URL}: {'woken up' if was_asleep else 'already awake'}, dashboard visible after {seconds} s")


if __name__ == "__main__":
    main()
