"""Leitura segura dos arquivos de uma pasta.

O scanner somente consulta nomes, tipos e tamanhos. Ele não abre o conteúdo,
não executa arquivos e não altera nada no disco.
"""

from collections.abc import Iterable
from dataclasses import dataclass
import logging
from pathlib import Path


logger = logging.getLogger(__name__)
PathLike = str | Path


@dataclass(frozen=True, slots=True)
class FileInfo:
    """Informações básicas de um arquivo encontrado pelo scanner."""

    path: Path
    size: int

    @property
    def name(self) -> str:
        """Nome do arquivo, incluindo a extensão."""
        return self.path.name

    @property
    def extension(self) -> str:
        """Extensão em letras minúsculas, ou texto vazio se não houver."""
        return self.path.suffix.lower()

    @property
    def location(self) -> Path:
        """Pasta na qual o arquivo está armazenado."""
        return self.path.parent


def _is_same_or_inside(path: Path, folder: Path) -> bool:
    """Informa se ``path`` é a própria pasta ou está dentro dela."""
    return path == folder or folder in path.parents


def _is_excluded(path: Path, excluded_folders: set[Path]) -> bool:
    """Verifica exclusões sem precisar acessar o conteúdo do caminho."""
    return any(_is_same_or_inside(path, folder) for folder in excluded_folders)


def scan_folder(
    folder: PathLike,
    *,
    recursive: bool = False,
    excluded_folders: Iterable[PathLike] | None = None,
) -> list[FileInfo]:
    """Lista os arquivos de uma pasta sem modificar o sistema de arquivos.

    Args:
        folder: Pasta de origem que será analisada.
        recursive: Se ``False`` (padrão), analisa somente o primeiro nível.
        excluded_folders: Pastas que não devem ser analisadas, como destinos
            da organização. Suas subpastas também são ignoradas.

    Returns:
        Uma lista ordenada de ``FileInfo``. O total é ``len(lista)``.

    Raises:
        FileNotFoundError: Se a pasta de origem não existir.
        NotADirectoryError: Se o caminho de origem não for uma pasta.
        ValueError: Se a origem for um link simbólico ou estiver excluída.
    """
    source = Path(folder).expanduser()

    if source.is_symlink():
        raise ValueError("A pasta de origem não pode ser um link simbólico.")
    if not source.exists():
        raise FileNotFoundError(f"A pasta não existe: {source}")
    if not source.is_dir():
        raise NotADirectoryError(f"O caminho não é uma pasta: {source}")

    source = source.resolve()
    excluded = {
        Path(path).expanduser().resolve()
        for path in (excluded_folders or ())
    }

    if _is_excluded(source, excluded):
        raise ValueError("A pasta de origem não pode estar na lista de exclusão.")

    found_files: list[FileInfo] = []
    pending_folders = [source]

    while pending_folders:
        current_folder = pending_folders.pop()

        try:
            entries = list(current_folder.iterdir())
        except PermissionError:
            logger.warning("Acesso negado à pasta: %s", current_folder)
            continue

        for entry in entries:
            # A verificação vem antes de is_file/is_dir para não seguir links.
            if entry.is_symlink():
                logger.info("Link simbólico ignorado: %s", entry)
                continue

            if entry.is_dir():
                if recursive and not _is_excluded(entry, excluded):
                    pending_folders.append(entry)
                continue

            if not entry.is_file() or _is_excluded(entry, excluded):
                continue

            try:
                found_files.append(FileInfo(path=entry, size=entry.stat().st_size))
            except FileNotFoundError:
                # O arquivo pode ter sido removido por outro programa durante a leitura.
                logger.info("Arquivo não encontrado durante a análise: %s", entry)

    return sorted(found_files, key=lambda item: str(item.path).casefold())
