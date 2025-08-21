#!/usr/bin/env python3
"""
Open each pagination link (2..N) from an Arxparrvalencia genealogy result page in new browser tabs.
Tested with Selenium 4.x and Chrome. Adjust START_URL to your page-1 URL.
"""

from urllib.parse import urljoin, urlparse
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import UnexpectedAlertPresentException, TimeoutException
import time

# ---- CONFIG ----
# Put your "page 1" URL here (the page that shows links 2..29). Example below:
START_URL = "https://www.arxparrvalencia.org/listados_genealogia.php?nom=&a1=&a2=&nompa=&nomma=&a2p=&a2m=&a2op=&a2om=&nomcon=&cognomcj=&cognomq=valero&llocnaix=&lins=&direccion=&llocpare=&llocmare=&labuopat=&labuapat=&labuomat=&labuamat=&lconyuge=&lloctots=paterna&profeq=&pagina=1&principio=&final=&principio_evento=&final_evento=&sexo=&llocevento=&causa_muerte=&observa=&filtre=C&orden=evento&Submit=BUSCAR"
OPEN_DELAY_SEC = 1   # small delay between opening tabs (tune if your browser blocks rapid opens)
WAIT_TIMEOUT = 200       # seconds to wait for the pager to appear

def main():
    # Launch Chrome (non-headless so the tabs actually open)
    options = webdriver.ChromeOptions()
    # You can uncomment the next line to start maximized
    # options.add_argument("--start-maximized")
    driver = webdriver.Chrome(options=options)

    try:
        driver.get(START_URL)

        # Wait until the pager with links "2 3 4 ..." is present.
        wait = WebDriverWait(driver, WAIT_TIMEOUT)
        try:
            # The page has a <center> with many <a> for page numbers.
            # We'll be flexible and grab any anchor where the href contains "listados_genealogia.php?pagina="
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "a[href*='listados_genealogia.php?pagina=']")))
        except TimeoutException:
            print("Couldn't find pagination links on the page. Is the URL correct and reachable?")
            return

        # Collect all matching links.
        anchors = driver.find_elements(By.CSS_SELECTOR, "a[href*='listados_genealogia.php?pagina=']")

        # Normalize to absolute URLs and keep unique order, skipping the current page and "Siguiente >"
        seen = set()
        page_links = []
        for a in anchors:
            href = a.get_attribute("href")
            if not href:
                continue
            # Convert any relative link to absolute (defensive)
            full = urljoin(driver.current_url, href)
            # Skip duplicates
            if full in seen:
                continue
            seen.add(full)
            # Skip if it looks like we're already on that page (same path+query with pagina=1)
            page_links.append(full)

        # Optional: sort by the numeric pagina=X if present so we open in numeric order.
        def pagina_num(u):
            try:
                qs = dict([kv.split("=", 1) for kv in urlparse(u).query.split("&") if "=" in kv])
                return int(qs.get("pagina", 0))
            except Exception:
                return 0
        page_links.sort(key=pagina_num)

        # If you only want to open pages 2..N (exclude 1), filter here:
        page_links = [u for u in page_links if pagina_num(u) >= 2]

        print(f"Opening {len(page_links)} tabs...")
        for u in page_links:
            try:
                # Using JS is the most reliable way to force a new tab without sending any key presses (the site blocks keyboard).
                driver.execute_script("window.open(arguments[0], '_blank');", u)
                time.sleep(OPEN_DELAY_SEC)
            except UnexpectedAlertPresentException:
                # The site throws 'EL TECLADO BLOQUEADO' on key events; just dismiss any alert if it pops up for any reason.
                try:
                    alert = driver.switch_to.alert
                    alert.accept()
                except Exception:
                    pass

        print("Done. Tabs should be open in your browser.")
        # Keep the original window focused
        driver.switch_to.window(driver.window_handles[0])

        # Leave the browser open so you can view the tabs. Comment the next line if you want the script to exit immediately.
        input("Press Enter to close the automated browser...")

    finally:
        try:
            driver.quit()
        except Exception:
            pass

if __name__ == "__main__":
    main()
