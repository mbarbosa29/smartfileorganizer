"""Prévia, movimentação confirmada, histórico e desfazer seguro."""

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
from collections.abc import Callable, Iterable

from app.classifier import classify_file
from app.safety import safe_destination, validate_source_file


DEFAULT_HISTORY = Path(__file__).resolve().parents[1] / "data" / "history.json"


@dataclass(frozen=True, slots=True)
class MovePlan:
    source: Path
    category: str
    destination: Path


def make_plan(source_folder: str | Path, files: Iterable[str | Path]) -> list[MovePlan]:
    """Cria uma prévia sem criar pastas nem mover arquivos."""
    folder = Path(source_folder).resolve()
    plans: list[MovePlan] = []
    reserved: set[Path] = set()
    for raw_path in files:
        source = Path(raw_path)
        validate_source_file(source, folder)
        category = classify_file(source)
        destination_folder = folder / category
        destination = safe_destination(destination_folder, source.name)
        # Também impede colisões entre arquivos que ainda serão movidos.
        index = 1
        original = destination
        while destination in reserved:
            destination = destination_folder / f"{original.stem} ({index}){original.suffix}"
            index += 1
        reserved.add(destination)
        plans.append(MovePlan(source=source, category=category, destination=destination))
    return plans


def _read_history(history_path: Path) -> list[dict]:
    if not history_path.exists():
        return []
    with history_path.open(encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, list):
        raise ValueError("O histórico está em formato inválido.")
    return data


def _write_history(history_path: Path, history: list[dict]) -> None:
    history_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = history_path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as file:
        json.dump(history, file, ensure_ascii=False, indent=2)
    temporary.replace(history_path)


def execute_plan(plans: Iterable[MovePlan], *, confirmed: bool = False,
                 history_path: str | Path = DEFAULT_HISTORY,
                 progress_callback: Callable[[int, int], None] | None = None) -> int:
    """Move os itens da prévia apenas com confirmação explícita e registra a ação."""
    if not confirmed:
        raise PermissionError("A organização exige confirmação explícita.")
    items = list(plans)
    # Revalidação evita executar uma prévia antiga e sobrescrever algo novo.
    for item in items:
        if not item.source.is_file() or item.source.is_symlink():
            raise FileNotFoundError(f"A prévia ficou desatualizada: {item.source}")
        if item.destination.exists() or item.destination.is_symlink():
            raise FileExistsError(f"Destino ocupado; gere uma nova prévia: {item.destination}")
    moved: list[dict[str, str]] = []
    try:
        for item in items:
            item.destination.parent.mkdir(exist_ok=True)
            shutil.move(str(item.source), str(item.destination))
            moved.append({"source": str(item.source), "destination": str(item.destination), "category": item.category})
            if progress_callback:
                progress_callback(len(moved), len(items))
    except Exception:
        # Tenta reverter somente os arquivos desta tentativa, sem sobrescrever nada.
        for record in reversed(moved):
            destination, source = Path(record["destination"]), Path(record["source"])
            if destination.exists() and not source.exists():
                shutil.move(str(destination), str(source))
        raise
    history_file = Path(history_path)
    history = _read_history(history_file)
    history.append({"timestamp": datetime.now(timezone.utc).isoformat(), "moves": moved})
    _write_history(history_file, history)
    return len(moved)


def load_history(history_path: str | Path = DEFAULT_HISTORY) -> list[dict]:
    """Retorna uma cópia das operações salvas, da mais recente à mais antiga."""
    return list(reversed(_read_history(Path(history_path))))


def undo_last(history_path: str | Path = DEFAULT_HISTORY) -> tuple[int, list[str]]:
    """Desfaz a última operação se cada origem estiver livre; nunca sobrescreve."""
    history_file = Path(history_path)
    history = _read_history(history_file)
    if not history:
        return 0, ["Não há operações no histórico."]
    operation = history[-1]
    moves = operation.get("moves", [])
    conflicts = [record["source"] for record in moves if Path(record["source"]).exists()]
    missing = [record["destination"] for record in moves if not Path(record["destination"]).is_file()]
    if conflicts or missing:
        messages = [f"Conflito no destino original: {path}" for path in conflicts]
        messages += [f"Arquivo movido não encontrado: {path}" for path in missing]
        return 0, messages
    for record in reversed(moves):
        source, destination = Path(record["source"]), Path(record["destination"])
        source.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(destination), str(source))
    history.pop()
    _write_history(history_file, history)
    return len(moves), []
