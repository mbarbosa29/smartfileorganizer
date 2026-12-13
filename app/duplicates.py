"""Identificação somente informativa de duplicados por SHA-256."""

from collections import defaultdict
import hashlib
from pathlib import Path
from collections.abc import Iterable


def sha256(path: str | Path, chunk_size: int = 1024 * 1024) -> str:
    """Calcula o hash de um arquivo em blocos, sem carregá-lo todo na memória."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as file:
        while chunk := file.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def find_duplicates(paths: Iterable[str | Path]) -> dict[str, list[Path]]:
    """Agrupa apenas conteúdos idênticos; esta função nunca altera arquivos."""
    candidates: dict[int, list[Path]] = defaultdict(list)
    for raw_path in paths:
        path = Path(raw_path)
        if path.is_file() and not path.is_symlink():
            candidates[path.stat().st_size].append(path)
    groups: dict[str, list[Path]] = {}
    for same_size in candidates.values():
        if len(same_size) < 2:
            continue
        by_hash: dict[str, list[Path]] = defaultdict(list)
        for path in same_size:
            by_hash[sha256(path)].append(path)
        groups.update({digest: group for digest, group in by_hash.items() if len(group) > 1})
    return groups
