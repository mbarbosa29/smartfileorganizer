"""Ponto de entrada do Smart File Organizer."""

from app.interface import SmartFileOrganizerApp


def main() -> None:
    """Inicia a interface; nenhum arquivo é lido até o usuário escolher uma pasta."""
    app = SmartFileOrganizerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
