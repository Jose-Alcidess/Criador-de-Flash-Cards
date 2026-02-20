# Flash Generator

Ferramenta de automação para conversão de documentos PDF em baralhos de estudo (Flashcards) para o Anki. Utiliza heurísticas de Expressões Regulares (Regex) para identificar padrões de perguntas e respostas em textos não estruturados.

## Funcionalidades

- **Extração Baseada em Padrões:**
  - *Legislativo:* Otimizado para artigos de lei (ex: "Art. 5º...").
  - *Chave-Valor:* Para definições e conceitos (ex: "Termo: Definição").
  - *Interrogativo:* Detecta perguntas e respostas diretas.
- **Interface Clean:** UI minimalista desenvolvida em Streamlit com foco em usabilidade.
- **Edição Prévia:** Tabela interativa (`st.data_editor`) para curadoria dos dados antes da geração.
- **Exportação Nativa:** Gera arquivos `.apkg` prontos para importação direta no Anki, com estilização CSS embutida.

## Instalação

Certifique-se de ter o Python 3.8+ instalado.

1. Instale as dependências necessárias:

```bash
pip install streamlit pdfplumber genanki pandas
```

## Como Usar

Execute a aplicação através do CLI do Streamlit:

```bash
streamlit run app.py
```

1. **Selecione o Padrão:** Escolha a estratégia de regex adequada ao seu documento.
2. **Upload:** Arraste o arquivo PDF para a área indicada.
3. **Revisão:** Valide e edite os pares de pergunta/resposta na tabela.
4. **Exportação:** Baixe o arquivo `.apkg` gerado.

## Estrutura do Projeto

- `app.py`: Aplicação monolítica contendo a camada de apresentação (UI), gerenciamento de estado e a classe `FlashcardEngine` (lógica de negócios).