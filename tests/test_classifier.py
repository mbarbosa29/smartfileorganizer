import unittest
from pathlib import Path

from app.classifier import classify_file


class ClassifierTests(unittest.TestCase):
    def test_known_extensions_are_classified_case_insensitively(self) -> None:
        self.assertEqual(classify_file(Path("RELATORIO.PDF")), "Documentos")
        self.assertEqual(classify_file(Path("foto.WebP")), "Imagens")
        self.assertEqual(classify_file(Path("app.py")), "Programação")

    def test_unknown_and_extensionless_files_go_to_other(self) -> None:
        self.assertEqual(classify_file("arquivo.xyz"), "Outros")
        self.assertEqual(classify_file("sem-extensao"), "Outros")
