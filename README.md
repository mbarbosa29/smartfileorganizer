# Smart File Organizer

Aplicativo desktop para Windows que organiza os arquivos do nível principal de uma pasta em categorias, com prévia, confirmação e desfazer seguro.

## Requisitos e execução

- Python 3.12 ou superior, com Tkinter (já incluído na instalação padrão do Python para Windows);
- nenhuma dependência externa.

No PowerShell, dentro da pasta do projeto:

```powershell
python main.py
```

## Como usar

1. Clique em **Selecionar pasta** e escolha uma pasta de teste.
2. Clique em **Analisar arquivos**. A tabela exibe nome, extensão, tamanho, categoria e localização.
3. Use o filtro, se desejar, e clique em **Organizar…**.
4. Confira a prévia: ela mostra a origem, categoria e o destino de cada item.
5. Clique em **Confirmar e organizar** e confirme novamente.

As categorias são configuradas em `config/categories.json`: Documentos, Imagens, Planilhas, Vídeos, Áudios, Compactados, Executáveis, Programação e Outros.

## Segurança

- Nenhum arquivo é movido antes da confirmação explícita.
- A análise inicial não é recursiva e ignora links simbólicos.
- Arquivos existentes nunca são substituídos: em conflitos, o destino recebe um sufixo como `arquivo (1).txt`.
- A busca de duplicados usa SHA-256 e apenas mostra grupos iguais; nunca exclui itens.
- Cada organização é salva em `data/history.json`.
- **Desfazer última** só restaura arquivos se o local original estiver livre e o arquivo movido ainda existir.

Recomenda-se testar primeiro com cópias ou arquivos fictícios. Não selecione pastas do sistema.

## Testes

```powershell
python -m unittest discover -s tests -v
```

Os testes usam diretórios temporários e cobrem scanner, classificação, duplicados, conflitos de nome, confirmação e desfazer.

## Estrutura

- `main.py`: inicia a interface gráfica;
- `app/scanner.py`: leitura segura de nomes e metadados;
- `app/classifier.py`: categorias por extensão;
- `app/organizer.py`: prévia, movimentação, histórico e desfazer;
- `app/duplicates.py`: comparação SHA-256;
- `app/interface.py`: interface Tkinter;
- `config/categories.json`: regras de classificação;
- `data/history.json`: histórico persistente.

## Executável opcional

Se quiser distribuir o programa como `.exe`, instale o PyInstaller manualmente e execute:

```powershell
python -m pip install pyinstaller
pyinstaller --onefile --windowed --name SmartFileOrganizer main.py
```

O executável será criado em `dist/SmartFileOrganizer.exe`.
