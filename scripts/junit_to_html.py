import argparse
import html
import xml.etree.ElementTree as ET
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Convert a JUnit XML report to HTML.")
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    root = ET.parse(args.input).getroot()
    test_cases = list(root.iter("testcase"))
    failures = []

    for test_case in test_cases:
        issue = test_case.find("failure")
        status = "Échec"
        if issue is None:
            issue = test_case.find("error")
            status = "Erreur"
        if issue is None:
            issue = test_case.find("skipped")
            status = "Ignoré"
        if issue is not None:
            failures.append((test_case, issue, status))

    skipped = sum(1 for case in test_cases if case.find("skipped") is not None)
    failed = sum(
        1
        for case in test_cases
        if case.find("failure") is not None or case.find("error") is not None
    )
    passed = len(test_cases) - skipped - failed

    rows = []
    for test_case, issue, status in failures:
        details = issue.get("message", "")
        if issue.text and issue.text.strip():
            details = f"{details}\n{issue.text.strip()}".strip()
        rows.append(
            "<tr>"
            f"<td>{html.escape(status)}</td>"
            f"<td>{html.escape(test_case.get('classname', ''))}</td>"
            f"<td>{html.escape(test_case.get('name', ''))}</td>"
            f"<td><pre>{html.escape(details)}</pre></td>"
            "</tr>"
        )

    if not rows:
        rows.append('<tr><td colspan="4">Aucun problème signalé.</td></tr>')

    report = f"""<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Rapport Burp Dastardly</title>
  <style>
    :root {{ color-scheme: light dark; font-family: system-ui, sans-serif; }}
    body {{ margin: 2rem auto; max-width: 1100px; padding: 0 1rem; }}
    .summary {{ display: flex; flex-wrap: wrap; gap: 1rem; }}
    .summary div {{ border: 1px solid #8886; border-radius: .5rem; padding: .8rem 1rem; }}
    table {{ border-collapse: collapse; margin-top: 1.5rem; width: 100%; }}
    th, td {{ border: 1px solid #8886; padding: .7rem; text-align: left; vertical-align: top; }}
    th {{ background: #8882; }}
    pre {{ margin: 0; overflow-wrap: anywhere; white-space: pre-wrap; }}
  </style>
</head>
<body>
  <h1>Rapport Burp Dastardly</h1>
  <section class="summary" aria-label="Résumé">
    <div>Contrôles : <strong>{len(test_cases)}</strong></div>
    <div>Réussis : <strong>{passed}</strong></div>
    <div>Problèmes : <strong>{failed}</strong></div>
    <div>Ignorés : <strong>{skipped}</strong></div>
  </section>
  <h2>Détails</h2>
  <table>
    <thead><tr><th>Résultat</th><th>Catégorie</th><th>Contrôle</th><th>Détails</th></tr></thead>
    <tbody>{"".join(rows)}</tbody>
  </table>
</body>
</html>
"""
    args.output.write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
