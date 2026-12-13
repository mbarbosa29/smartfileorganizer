"""Interface Tkinter para análise e organização segura de uma pasta."""

from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from app.classifier import classify_file
from app.duplicates import find_duplicates
from app.organizer import MovePlan, execute_plan, load_history, make_plan, undo_last
from app.scanner import FileInfo, scan_folder


class SmartFileOrganizerApp(tk.Tk):
    """Janela principal. Ação destrutiva só ocorre após confirmação na prévia."""

    def __init__(self) -> None:
        super().__init__()
        self.title("Smart File Organizer")
        self.geometry("980x640")
        self.minsize(760, 480)
        self.folder: Path | None = None
        self.files: list[FileInfo] = []
        self.category_filter = tk.StringVar(value="Todas")
        self.folder_label = tk.StringVar(value="Nenhuma pasta selecionada")
        self.status = tk.StringVar(value="Selecione uma pasta para começar.")
        self._build()

    def _build(self) -> None:
        style = ttk.Style(self)
        style.configure("Title.TLabel", font=("Segoe UI", 16, "bold"))
        container = ttk.Frame(self, padding=16)
        container.pack(fill="both", expand=True)
        ttk.Label(container, text="Smart File Organizer", style="Title.TLabel").pack(anchor="w")
        ttk.Label(container, text="Analise primeiro. A organização só acontece após sua confirmação.").pack(anchor="w", pady=(0, 12))

        controls = ttk.Frame(container)
        controls.pack(fill="x")
        ttk.Button(controls, text="Selecionar pasta", command=self.select_folder).pack(side="left")
        ttk.Button(controls, text="Analisar arquivos", command=self.analyze).pack(side="left", padx=6)
        ttk.Button(controls, text="Organizar…", command=self.preview).pack(side="left")
        ttk.Button(controls, text="Buscar duplicados", command=self.duplicates).pack(side="left", padx=6)
        ttk.Button(controls, text="Desfazer última", command=self.undo).pack(side="left")
        ttk.Button(controls, text="Histórico", command=self.history).pack(side="right")
        ttk.Label(container, textvariable=self.folder_label, wraplength=900).pack(anchor="w", pady=10)

        filters = ttk.Frame(container)
        filters.pack(fill="x", pady=(0, 8))
        ttk.Label(filters, text="Filtro:").pack(side="left")
        options = ["Todas", "Documentos", "Imagens", "Planilhas", "Vídeos", "Áudios", "Compactados", "Executáveis", "Programação", "Outros"]
        combo = ttk.Combobox(filters, textvariable=self.category_filter, values=options, state="readonly", width=18)
        combo.pack(side="left", padx=6)
        combo.bind("<<ComboboxSelected>>", lambda _: self.refresh_table())
        self.count_label = ttk.Label(filters, text="0 arquivos")
        self.count_label.pack(side="right")

        columns = ("name", "extension", "size", "category", "location")
        self.table = ttk.Treeview(container, columns=columns, show="headings", selectmode="none")
        headings = {"name": "Nome", "extension": "Extensão", "size": "Tamanho", "category": "Categoria", "location": "Localização"}
        widths = {"name": 220, "extension": 85, "size": 100, "category": 120, "location": 320}
        for column in columns:
            self.table.heading(column, text=headings[column])
            self.table.column(column, width=widths[column], anchor="w")
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.progress = ttk.Progressbar(container, mode="determinate")
        self.progress.pack(fill="x", pady=(10, 3))
        ttk.Label(container, textvariable=self.status).pack(anchor="w")

    def select_folder(self) -> None:
        chosen = filedialog.askdirectory(title="Escolha a pasta a analisar")
        if chosen:
            self.folder = Path(chosen)
            self.folder_label.set(str(self.folder))
            self.files = []
            self.refresh_table()
            self.status.set("Pasta selecionada. Clique em “Analisar arquivos”.")

    def analyze(self) -> None:
        if not self.folder:
            messagebox.showinfo("Escolha uma pasta", "Selecione uma pasta antes de analisar.")
            return
        try:
            self.files = scan_folder(self.folder)
        except (OSError, ValueError) as error:
            messagebox.showerror("Não foi possível analisar", str(error))
            return
        self.refresh_table()
        self.status.set(f"Análise concluída: {len(self.files)} arquivo(s) no nível principal.")

    def refresh_table(self) -> None:
        self.table.delete(*self.table.get_children())
        selected = self.category_filter.get()
        visible = [item for item in self.files if selected == "Todas" or classify_file(item.path) == selected]
        for item in visible:
            self.table.insert("", "end", values=(item.name, item.extension or "—", self._size(item.size), classify_file(item.path), item.location))
        self.count_label.config(text=f"{len(visible)} de {len(self.files)} arquivo(s)")

    @staticmethod
    def _size(size: int) -> str:
        for unit in ("B", "KB", "MB", "GB"):
            if size < 1024 or unit == "GB":
                return f"{size:.1f} {unit}" if unit != "B" else f"{size} B"
            size /= 1024
        return f"{size} B"

    def preview(self) -> None:
        if not self.folder or not self.files:
            messagebox.showinfo("Nada para organizar", "Analise uma pasta com arquivos primeiro.")
            return
        try:
            plans = make_plan(self.folder, [file.path for file in self.files])
        except (OSError, ValueError) as error:
            messagebox.showerror("Prévia indisponível", str(error))
            return
        window = tk.Toplevel(self)
        window.title(f"Prévia — {len(plans)} arquivo(s)")
        window.geometry("850x450")
        ttk.Label(window, text=f"{len(plans)} arquivo(s) serão movidos somente se você confirmar.", padding=12).pack(anchor="w")
        table = ttk.Treeview(window, columns=("source", "category", "destination"), show="headings")
        for column, heading, width in (("source", "Original", 300), ("category", "Categoria", 130), ("destination", "Destino", 380)):
            table.heading(column, text=heading); table.column(column, width=width)
        for item in plans:
            table.insert("", "end", values=(item.source.name, item.category, item.destination))
        table.pack(fill="both", expand=True, padx=12, pady=(0, 8))
        ttk.Button(window, text="Confirmar e organizar", command=lambda: self._confirm(plans, window)).pack(pady=(0, 12))

    def _confirm(self, plans: list[MovePlan], window: tk.Toplevel) -> None:
        if not messagebox.askyesno("Confirmação", "Mover os arquivos exibidos? Nenhum arquivo será substituído.", parent=window):
            return
        try:
            self.progress.configure(maximum=len(plans), value=0)
            count = execute_plan(plans, confirmed=True, progress_callback=self._update_progress)
        except (OSError, ValueError, PermissionError) as error:
            messagebox.showerror("Organização interrompida", str(error), parent=window)
            return
        window.destroy()
        self.analyze()
        self.status.set(f"Organização concluída: {count} arquivo(s) movidos.")

    def _update_progress(self, completed: int, total: int) -> None:
        """Atualiza a janela entre cada movimento confirmado."""
        self.progress.configure(maximum=total, value=completed)
        self.update_idletasks()

    def duplicates(self) -> None:
        if not self.files:
            messagebox.showinfo("Nada para comparar", "Analise uma pasta com arquivos primeiro.")
            return
        groups = find_duplicates(file.path for file in self.files)
        if not groups:
            messagebox.showinfo("Duplicados", "Nenhum arquivo duplicado foi encontrado.")
            return
        text = "\n\n".join("\n".join(str(path) for path in paths) for paths in groups.values())
        self._show_text("Duplicados encontrados (nenhum foi excluído)", text)

    def history(self) -> None:
        operations = load_history()
        if not operations:
            self._show_text("Histórico", "Ainda não há movimentações registradas.")
            return
        text = "\n\n".join(f"{op.get('timestamp', 'sem data')}\n" + "\n".join(f"{m['source']} → {m['destination']}" for m in op.get("moves", [])) for op in operations)
        self._show_text("Histórico", text)

    def undo(self) -> None:
        count, messages = undo_last()
        if messages:
            messagebox.showwarning("Desfazer não executado", "\n".join(messages))
            return
        self.analyze()
        self.status.set(f"{count} arquivo(s) restaurados com segurança.")

    def _show_text(self, title: str, content: str) -> None:
        window = tk.Toplevel(self); window.title(title); window.geometry("800x450")
        text = tk.Text(window, wrap="word", padx=10, pady=10)
        text.insert("1.0", content); text.configure(state="disabled")
        text.pack(fill="both", expand=True)
