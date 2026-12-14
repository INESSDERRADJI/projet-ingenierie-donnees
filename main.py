# main.py : lance toutes les etapes du pipeline dans l'ordre, et s'arrete a la premiere erreur.

from pathlib import Path
import subprocess
import sys


def main():
    racine = Path(__file__).resolve().parent
    scripts = [
        "src/harmonise.py",
        "src/exploration/verification_avant_jointures.py",
        "src/preparation_jointures.py",
        "src/01_ajustement.py",
        "src/02_jointures_json.py",
        "src/03_validation.py",
        "src/04_carte.py",
    ]

    for numero, script in enumerate(scripts, start=1):
        print(f"\n[{numero}/{len(scripts)}] {script}", flush=True)
        try:
            subprocess.run(
                [sys.executable, str(racine / script)],
                cwd=racine,
                check=True,
            )
        except subprocess.CalledProcessError as erreur:
            print(
                f"Arrêt du pipeline. Échec de {script} "
                f"(code {erreur.returncode}).",
                file=sys.stderr,
            )
            return erreur.returncode

    print("\nPipeline terminé.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
