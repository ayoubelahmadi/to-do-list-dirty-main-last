from time import sleep

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import json
from pathlib import Path

RESULT_PATH = Path("result_test_selenium.json")
TEST_CASE_ID = "TC016"

BASE_URL = "http://127.0.0.1:8000/"

def save_selenium_result(test_case_id: str, status: str, message: str = ""):
    """
    Sauvegarde ou met à jour le résultat d'un test E2E dans result_test_selenium.json.
    Si le fichier existe déjà, on fusionne les résultats.
    """
    if RESULT_PATH.exists():
        with RESULT_PATH.open(encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = {"tests": []}

    tests = data.get("tests", [])

    # On cherche si ce test existe déjà
    existing = None
    for t in tests:
        if t.get("test_case_id") == test_case_id:
            existing = t
            break

    if existing:
        existing["status"] = status
        existing["message"] = message
    else:
        tests.append(
            {
                "test_case_id": test_case_id,
                "status": status,
                "message": message,
            }
        )

    data["tests"] = tests

    # Recalcul des stats
    total = len(tests)
    passed = sum(1 for t in tests if t.get("status") == "passed")
    failed = sum(1 for t in tests if t.get("status") == "failed")

    data["total_tests"] = total
    data["success"] = passed
    data["failures"] = failed
    data["errors"] = 0  # pas géré finement ici

    with RESULT_PATH.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

    print(f"\nRésultat E2E ({test_case_id}) enregistré dans {RESULT_PATH.resolve()}")

def get_driver(headless: bool = True):
    options = Options()
    if headless:
        options.add_argument("--headless=new")

    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.implicitly_wait(5)
    return driver


def count_tasks(driver):
    """Compte les tâches sur la page d'accueil (éléments .item-row)."""
    driver.get(BASE_URL)

    # On attend que la page soit chargée
    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, ".center-column"))
    )

    rows = driver.find_elements(By.CSS_SELECTOR, ".item-row")
    return len(rows)


def create_task(driver, title: str):
    """Crée une tâche via le formulaire de la home."""
    driver.get(BASE_URL)

    # Champ de saisie (name="title")
    input_title = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.NAME, "title"))
    )

    input_title.clear()
    input_title.send_keys(title)

    # Soumission du formulaire : soit en submit(), soit en cliquant sur le bouton
    input_title.submit()

    # Attendre le retour sur la home
    WebDriverWait(driver, 10).until(
        EC.url_to_be(BASE_URL)
    )


def delete_one_task(driver):
    """
    Supprime une tâche :
    - Clique sur un bouton/lien de suppression sur la home
    - Confirme sur la page de confirmation
    On ne se soucie pas de quelle tâche exactement : on en supprime juste 1.
    """
    driver.get(BASE_URL)

    # Bouton "Supprimer" dans la liste (btn-danger)
    delete_btn = WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable(
            (By.CSS_SELECTOR, "a.btn-danger, button.btn-danger")
        )
    )
    delete_btn.click()

    # On est maintenant sur la page de confirmation
    # Il y a un formulaire avec un submit (class="btn-danger" normalement)
    confirm_btn = WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable(
            (
                By.CSS_SELECTOR,
                "input[type=submit].btn-danger, button.btn-danger, form button[type=submit]",
            )
        )
    )
    confirm_btn.click()

    # Retour à la home
    WebDriverWait(driver, 10).until(
        EC.url_to_be(BASE_URL)
    )

def create_tasks(driver, n: int):
    """Crée n tâches."""
    for i in range(n):
        create_task(driver, f"Tâche auto {i+1}")
        sleep(0.3)

def delete_tasks(driver, n: int):
    """Supprime n tâches une par une."""
    for _ in range(n):
        delete_one_task(driver)
        sleep(0.3)

def main():
    driver = None
    try:
        driver = get_driver(headless=False)
        print("Ouverture de l'application…")

        initial_count = count_tasks(driver)
        print(f"Nombre initial de tâches : {initial_count}")

        print("Création de 10 tâches…")
        create_tasks(driver, 10)
        after_create = count_tasks(driver)
        print(f"Nombre de tâches après création : {after_create}")

        print("Suppression de 10 tâches…")
        delete_tasks(driver, 10)
        final_count = count_tasks(driver)
        print(f"Nombre final de tâches : {final_count}")

        if after_create == initial_count + 10 and final_count == initial_count:
            print("\n Test E2E Selenium T0XX réussi !")
            save_selenium_result(TEST_CASE_ID, "passed")
        else:
            print("\n Test E2E Selenium T0XX échoué (compteurs incorrects).")
            save_selenium_result(
                "failed",
                f"initial={initial_count}, after_create={after_create}, final={final_count}",
            )
    except Exception as e:
        print("\n Test E2E Selenium T0XX échoué :")
        print(e)
        save_selenium_result(TEST_CASE_ID, "failed", str(e))
    finally:
        if driver is not None:
            driver.quit()

if __name__ == "__main__":
    main()
