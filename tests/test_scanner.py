"""Testes do scanner usando somente pastas e arquivos temporários."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app.scanner import FileInfo, scan_folder


class ScannerTests(unittest.TestCase):
    """Valida a leitura segura sem tocar em arquivos pessoais."""

    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def create_file(self, relative_path: str, content: bytes = b"teste") -> Path:
        """Cria um arquivo fictício e suas pastas dentro da área temporária."""
        file_path = self.root / relative_path
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_bytes(content)
        return file_path

    def test_lists_file_metadata_without_recursing_by_default(self) -> None:
        document = self.create_file("relatorio.TXT", b"abc")
        self.create_file("foto.jpg", b"1234")
        self.create_file("subpasta/escondido.pdf")

        result = scan_folder(self.root)

        self.assertEqual(len(result), 2)
        self.assertEqual({item.name for item in result}, {"relatorio.TXT", "foto.jpg"})

        document_info = next(item for item in result if item.path == document)
        self.assertIsInstance(document_info, FileInfo)
        self.assertEqual(document_info.extension, ".txt")
        self.assertEqual(document_info.size, 3)
        self.assertEqual(document_info.location, self.root)

    def test_recursive_option_includes_subfolders(self) -> None:
        self.create_file("raiz.txt")
        self.create_file("documentos/nota.md")
        self.create_file("documentos/antigos/planilha.csv")

        result = scan_folder(self.root, recursive=True)

        self.assertEqual(len(result), 3)
        self.assertTrue(all(item.path.is_relative_to(self.root) for item in result))

    def test_empty_folder_returns_empty_list(self) -> None:
        self.assertEqual(scan_folder(self.root), [])

    def test_missing_folder_raises_error(self) -> None:
        with self.assertRaises(FileNotFoundError):
            scan_folder(self.root / "nao-existe")

    def test_file_as_source_raises_error(self) -> None:
        file_path = self.create_file("arquivo.txt")

        with self.assertRaises(NotADirectoryError):
            scan_folder(file_path)

    def test_excluded_folder_and_its_children_are_ignored(self) -> None:
        self.create_file("manter.txt")
        self.create_file("Organizadas/nao-ler.txt")
        self.create_file("Organizadas/Documentos/tambem-nao-ler.txt")

        result = scan_folder(
            self.root,
            recursive=True,
            excluded_folders=[self.root / "Organizadas"],
        )

        self.assertEqual([item.name for item in result], ["manter.txt"])

    def test_excluded_source_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            scan_folder(self.root, excluded_folders=[self.root])

    def test_symbolic_links_are_ignored(self) -> None:
        target_file = self.create_file("real.txt")
        self.create_file("pasta-real/interno.txt")
        file_link = self.root / "atalho.txt"
        folder_link = self.root / "atalho-pasta"
        simulated_links = {file_link, folder_link}

        # O Windows pode exigir privilégios para criar links reais. A simulação
        # permite testar a regra do scanner sem mudar permissões do computador.
        with patch.object(
            Path,
            "is_symlink",
            autospec=True,
            side_effect=lambda path: path in simulated_links,
        ):
            result = scan_folder(self.root, recursive=True)

        self.assertNotIn(file_link, [item.path for item in result])
        self.assertNotIn(target_file.parent / "atalho-pasta" / "interno.txt", [
            item.path for item in result
        ])
        self.assertEqual(len(result), 2)
        self.assertTrue(all(item.path not in simulated_links for item in result))

    def test_source_symbolic_link_is_rejected(self) -> None:
        source_link = self.root / "atalho"

        with patch.object(Path, "is_symlink", autospec=True, return_value=True):
            with self.assertRaises(ValueError):
                scan_folder(source_link)

    def test_results_are_sorted_case_insensitively(self) -> None:
        for name in ("c.txt", "A.txt", "b.txt"):
            self.create_file(name)

        result = scan_folder(str(self.root))

        self.assertEqual([item.name for item in result], ["A.txt", "b.txt", "c.txt"])

    def test_scan_does_not_change_files_or_folders(self) -> None:
        original_file = self.create_file("pasta/arquivo.bin", b"conteudo original")
        before = set(self.root.rglob("*"))

        scan_folder(self.root, recursive=True)

        self.assertEqual(set(self.root.rglob("*")), before)
        self.assertEqual(original_file.read_bytes(), b"conteudo original")


if __name__ == "__main__":
    unittest.main()
