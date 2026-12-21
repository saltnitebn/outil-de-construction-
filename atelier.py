"""Point d'entrée d'Atelier.exe (compilé par .github/workflows/windows.yml)."""
import sys

from mcbuild.app import lancer

if __name__ == "__main__":
    sys.exit(lancer())
