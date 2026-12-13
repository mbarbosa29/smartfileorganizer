"""Classificação de arquivos por extensão, configurada em JSON."""

import json
from pathlib import Path


DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "config" / "categories.json"


def load_categories(config_path: str | Path = DEFAULT_CONFIG) -> dict[str, set[str]]:
    """Carrega e valida as categorias. Extensões são normalizadas em minúsculas."""
    path = Path(config_path)
    with path.open(encoding="utf-8") as file:
        raw = json.load(file)
    if not isinstance(raw, dict) or "Outros" not in raw:
        raise ValueError("A configuração deve conter categorias e a categoria 'Outros'.")
    categories: dict[str, set[str]] = {}
    seen: set[str] = set()
    for name, extensions in raw.items():
        if not isinstance(name, str) or not isinstance(extensions, list):
            raise ValueError("Categorias e extensões devem ter formato válido.")
        normalized = {str(extension).lower() for extension in extensions}
        duplicate = seen.intersection(normalized)
        if duplicate:
            raise ValueError(f"Extensões repetidas na configuração: {sorted(duplicate)}")
        seen.update(normalized)
        categories[name] = normalized
    return categories


def classify_extension(extension: str, categories: dict[str, set[str]] | None = None) -> str:
    """Devolve a categoria da extensão; extensões não mapeadas são ``Outros``."""
    extension = extension.lower()
    for category, extensions in (categories or load_categories()).items():
        if extension in extensions:
            return category
    return "Outros"


def classify_file(path: str | Path, categories: dict[str, set[str]] | None = None) -> str:
    """Classifica um caminho pelo último sufixo, sem abrir o arquivo."""
    return classify_extension(Path(path).suffix, categories)
