import json
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.common.exceptions import TimeoutException

RESULT_PATH = Path("result_test_selenium.json")
TC_ID = "TC017"

BASE_URL = "http://127.0.0.1:8000/"


# ---------------- Reporting JSON ----------------

def load_existing_selenium_results():
    if RESULT_PATH.exists():
        try:
            with RESULT_PATH.open(encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_selenium_result(test_case_id: str, status: str, message: str = ""):
    """
    Sauvegarde/merge le résultat TC017 dans result_test_selenium.json
    au format compatible avec test_report.py.
    """
    data = load_existing_selenium_results()

    tests = data.get("tests", [])
    # Retirer un éventuel ancien résultat pour ce TC
    tests = [t for t in tests if t.get("test_case_id") != test_case_id]

    tests.append(
        {
            "test_case_id": test_case_id,
            "status": status,
            "message": message,
        }
    )

    # Recalcul des compteurs basiques
    total = len(tests)
    failures = sum(1 for t in tests if t.get("status") == "failed")
    success = sum(1 for t in tests if t.get("status") == "passed")

    data = {
        "tests": tests,
        "total_tests": total,
        "failures": failures,
        "errors": 0,
        "success": success,
    }

    with RESULT_PATH.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

    print(f"\nRésultat E2E (TC {test_case_id}) enregistré dans {RESULT_PATH.resolve()}")


# ---------------- Selenium helpers ----------------

def get_driver(headless: bool = False):
    options = Options()
    if headless:
        options.add_argument("--headless=new")

    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.implicitly_wait(5)
    # Évite que driver.get() bloque trop longtemps si Chrome est planté
    driver.set_page_load_timeout(30)
    return driver


def wait_home_loaded(driver):
    """
    Attends que la page d'accueil soit chargée.
    Si la page ne se charge pas (mauvaise URL / serveur down),
    cette fonction lèvera un TimeoutException au bout de 10s.
    """
    try:
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, ".center-column"))
        )
    except TimeoutException:
        raise TimeoutException(
            "Timeout en attendant .center-column — "
            "vérifie que le serveur Django tourne bien sur BASE_URL"
        )


def task_titles_on_home(driver):
    """
    Retourne (titles, rows) où
    - titles = liste des titres de tâches (texte dans <span> inside .item-row)
    - rows = liste des WebElements .item-row
    """
    driver.get(BASE_URL)
    wait_home_loaded(driver)

    rows = driver.find_elements(By.CSS_SELECTOR, ".item-row")
    titles = []

    for row in rows:
        try:
            span = row.find_element(By.CSS_SELECTOR, "span")
            titles.append(span.text.strip())
        except Exception:
            titles.append(row.text.strip())

    # Debug utile si quelque chose ne va pas
    print("Titres trouvés sur la home:", titles)

    return titles, rows


def create_task(driver, title: str):
    driver.get(BASE_URL)
    wait_home_loaded(driver)

    input_title = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.NAME, "title"))
    )

    input_title.clear()
    input_title.send_keys(title)
    input_title.submit()

    # attendre le retour sur la home
    WebDriverWait(driver, 10).until(
        EC.url_to_be(BASE_URL)
    )


def delete_task_by_title(driver, title: str):
    titles, rows = task_titles_on_home(driver)

    target_row = None
    for row in rows:
        try:
            span = row.find_element(By.CSS_SELECTOR, "span")
            if span.text.strip() == title:
                target_row = row
                break
        except Exception:
            continue

    if not target_row:
        raise RuntimeError(f"Tâche '{title}' introuvable pour suppression. Titres vus: {titles}")

    delete_btn = target_row.find_element(
        By.CSS_SELECTOR, "a.btn-danger, button.btn-danger"
    )
    delete_btn.click()

    confirm_btn = WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable(
            (
                By.CSS_SELECTOR,
                "input[type=submit].btn-danger, button.btn-danger, form button[type=submit]",
            )
        )
    )
    confirm_btn.click()

    WebDriverWait(driver, 10).until(
        EC.url_to_be(BASE_URL)
    )


# ---------------- Main TC017 ----------------

def main():
    driver = None
    try:
        driver = get_driver(headless=False)
        print("Ouverture de l'application pour TC017…")

        # 1) Création de la première tâche
        first_title = "E2E cross 1 – à garder"
        create_task(driver, first_title)

        # Vérifier qu'elle est bien présente
        titles, _ = task_titles_on_home(driver)
        if first_title not in titles:
            msg = f"Première tâche non trouvée après création. Titres: {titles}"
            print("❌ TC017 :", msg)
            save_selenium_result(TC_ID, "failed", msg)
            return

        # 2) Création de la seconde tâche
        second_title = "E2E cross 2 – à supprimer"
        create_task(driver, second_title)

        titles, _ = task_titles_on_home(driver)
        if second_title not in titles:
            msg = f"Deuxième tâche non trouvée après création. Titres: {titles}"
            print("❌ TC017 :", msg)
            save_selenium_result(TC_ID, "failed", msg)
            return

        # 3) Suppression de la seconde tâche
        delete_task_by_title(driver, second_title)

        # 4) Vérifier que la première tâche est toujours là
        titles, _ = task_titles_on_home(driver)
        if first_title in titles and second_title not in titles:
            print("✅ TC017 : la première tâche est toujours présente après suppression de la seconde.")
            save_selenium_result(TC_ID, "passed")
        else:
            msg = f"Incohérence après suppression de la seconde tâche. Titres restants: {titles}"
            print("❌ TC017 :", msg)
            save_selenium_result(TC_ID, "failed", msg)

    except Exception as e:
        print("\n❌ TC017 : erreur lors du test E2E cross.")
        print(e)
        save_selenium_result(TC_ID, "failed", str(e))

    finally:
        if driver is not None:
            driver.quit()


if __name__ == "__main__":
    main()
