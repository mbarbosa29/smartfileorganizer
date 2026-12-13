"""Validações compartilhadas que evitam perda acidental de arquivos."""

from pathlib import Path


def is_same_or_inside(path: Path, folder: Path) -> bool:
    """Informa se ``path`` é ou está dentro de ``folder``."""
    return path == folder or folder in path.parents


def safe_destination(destination_folder: Path, filename: str) -> Path:
    """Gera um destino inexistente, acrescentando `` (n)`` se necessário."""
    candidate = destination_folder / filename
    counter = 1
    while candidate.exists() or candidate.is_symlink():
        candidate = destination_folder / f"{Path(filename).stem} ({counter}){Path(filename).suffix}"
        counter += 1
    return candidate


def validate_source_file(path: Path, source_folder: Path) -> None:
    """Recusa links, arquivos ausentes e caminhos fora da pasta escolhida."""
    if path.is_symlink():
        raise ValueError(f"Links simbólicos não podem ser movidos: {path}")
    if not path.is_file():
        raise FileNotFoundError(f"Arquivo não encontrado: {path}")
    if path.parent.resolve() != source_folder.resolve():
        raise ValueError("Por segurança, só são organizados arquivos do nível principal.")
