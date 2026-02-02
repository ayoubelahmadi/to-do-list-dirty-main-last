import json
import subprocess
from pathlib import Path
import shutil

RESULT_PATH = Path("result_test_accessibility.json")

# Tests d’accessibilité : id -> URL
ACCESS_TESTS = {
    "TC021": "http://127.0.0.1:8000/",
    "TC022": "http://127.0.0.1:8000/update_task/1/",
    "TC023": "http://127.0.0.1:8000/delete/1/",
}


def run_pa11y(tc_id: str, url: str):
    """
    Lance pa11y sur l’URL donnée, en WCAG 2.1 niveau A.
    Retourne (status, issues_list).
    status = "passed" si aucune issue, "failed" sinon.
    """
    print(f"\n[pa11y] Running {tc_id} on {url}...")

    # Trouver l'exécutable pa11y (Windows / Linux / Mac)
    pa11y_cmd = shutil.which("pa11y") or shutil.which("pa11y.cmd")
    if not pa11y_cmd:
        print("❌ pa11y introuvable sur le PATH.")
        print("   Vérifie que Node.js est installé et que tu as fait : npm install -g pa11y")
        return "failed", [{"error": "pa11y_not_found"}]

    try:
        result = subprocess.run(
            [
                pa11y_cmd,
                url,
                "--standard",
                "WCAG2A",
                "--reporter",
                "json",
            ],
            capture_output=True,
            text=True,
            timeout=60,  # pour éviter de rester bloqué indéfiniment
        )
    except subprocess.TimeoutExpired:
        print("❌ pa11y a dépassé le timeout (60s).")
        return "failed", [{"error": "timeout"}]

    if result.returncode not in (0, 2):
        print("❌ Erreur pa11y :")
        print(result.stderr)
        return "failed", [{"error": "pa11y_error", "stderr": result.stderr}]

    try:
        issues = json.loads(result.stdout or "[]")
    except json.JSONDecodeError:
        print("❌ Impossible de parser la sortie JSON de pa11y.")
        return "failed", [{"error": "invalid_json", "raw": result.stdout}]

    status = "passed" if len(issues) == 0 else "failed"
    print(f"[pa11y] {tc_id} -> {status.upper()} (issues: {len(issues)})")
    return status, issues


def main():
    print("=== Accessibility tests (pa11y / WCAG 2.1 A) ===")

    results = {
        "tests": [],
        "total_tests": len(ACCESS_TESTS),
        "failures": 0,
        "errors": 0,
        "success": 0,
    }

    for tc_id, url in ACCESS_TESTS.items():
        status, issues = run_pa11y(tc_id, url)

        if status == "passed":
            results["success"] += 1
        else:
            results["failures"] += 1

        results["tests"].append(
            {
                "test_case_id": tc_id,
                "status": status,
                "issues": issues,
            }
        )

    # Sauvegarde du JSON
    with RESULT_PATH.open("w", encoding="utf-8") as f:
        json.dump(results, f, indent=4, ensure_ascii=False)

    print(f"\nRésultats d’accessibilité enregistrés dans {RESULT_PATH.resolve()}")
    print(
        f"Résumé: {results['success']} passed / "
        f"{results['failures']} failed / total {results['total_tests']}"
    )


if __name__ == "__main__":
    main()
