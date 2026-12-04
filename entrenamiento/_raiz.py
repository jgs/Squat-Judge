"""Permite ejecutar estos guiones desde cualquier carpeta.

Los guiones de entrenamiento reutilizan módulos de la aplicación (red, normalización, contratos) que viven
en la raíz del proyecto. Al importarse, este módulo añade la raíz a la ruta de importación y expone ROOT.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
