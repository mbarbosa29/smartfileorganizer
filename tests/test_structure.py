"""Testes iniciais da estrutura e das configurações do projeto."""

import json
from pathlib import Path
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class ProjectStructureTests(unittest.TestCase):
    """Verifica apenas a base criada na Etapa 1."""

    def test_required_paths_exist(self) -> None:
        required_paths = (
            "main.py",
            "app/__init__.py",
            "app/interface.py",
            "app/scanner.py",
            "app/classifier.py",
            "app/organizer.py",
            "app/duplicates.py",
            "app/safety.py",
            "config/categories.json",
            "data/history.json",
            "logs",
            "requirements.txt",
            "README.md",
        )
        for relative_path in required_paths:
            with self.subTest(path=relative_path):
                self.assertTrue((PROJECT_ROOT / relative_path).exists())

    def test_categories_are_valid_and_complete(self) -> None:
        categories_path = PROJECT_ROOT / "config" / "categories.json"
        with categories_path.open(encoding="utf-8") as file:
            categories = json.load(file)

        expected_categories = {
            "Documentos",
            "Imagens",
            "Planilhas",
            "Vídeos",
            "Áudios",
            "Compactados",
            "Executáveis",
            "Programação",
            "Outros",
        }
        self.assertEqual(set(categories), expected_categories)
        self.assertEqual(categories["Outros"], [])

    def test_history_starts_empty(self) -> None:
        history_path = PROJECT_ROOT / "data" / "history.json"
        with history_path.open(encoding="utf-8") as file:
            self.assertEqual(json.load(file), [])

    def test_tkinter_is_available(self) -> None:
        import tkinter

        self.assertGreaterEqual(tkinter.TkVersion, 8.6)


if __name__ == "__main__":
    unittest.main()
