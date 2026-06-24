# pdf-to-flashcards

API em Python FastAPI que recebe um PDF, extrai o texto, envia para a OpenAI Responses API com o prompt obrigatório e retorna CSV bruto em `text/csv`, pronto para importar no Noji/Anki.

## Requisitos

- Python 3.10+
- Uma chave da OpenAI em `OPENAI_API_KEY`

## Instalação

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Configuração

```bash
set OPENAI_API_KEY=sua_chave_aqui
```

Opcionalmente, escolha outro modelo:

```bash
set OPENAI_MODEL=gpt-4.1-mini
```

## Rodar a API

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Endpoint:

```text
POST /process-pdf
```

Campo multipart:

```text
file
```

Resposta:

```text
text/csv
```

## Exemplo com curl

```bash
curl -X POST "http://localhost:8000/process-pdf" ^
  -F "file=@C:\caminho\arquivo.pdf" ^
  -o flashcards.csv
```

## Como chamar pelo Atalhos do iPhone

1. Abra o app Atalhos.
2. Crie um novo atalho.
3. Adicione a ação "Selecionar Arquivo".
4. Ative a seleção de PDFs.
5. Adicione a ação "Obter Conteúdo de URL".
6. Configure a URL:

```text
http://SEU_IP_LOCAL:8000/process-pdf
```

7. Em "Método", escolha `POST`.
8. Em "Corpo da Solicitação", escolha `Formulário`.
9. Adicione um campo:

```text
Nome: file
Tipo: Arquivo
Valor: Arquivo selecionado
```

10. Adicione a ação "Salvar Arquivo".
11. Salve o resultado como `flashcards.csv`.

Observação: no iPhone, `localhost` aponta para o próprio iPhone. Use o IP do computador que está rodando a API, por exemplo:

```text
http://192.168.1.50:8000/process-pdf
```

O computador e o iPhone precisam estar na mesma rede.

## Erros tratados

- PDF enviado vazio: `400`
- PDF inválido: `400`
- PDF sem texto extraível: `400`
- `OPENAI_API_KEY` ausente: `500`
- Erro da OpenAI: `502`
- Resposta vazia da OpenAI: `502`

## Testes

```bash
pytest
```
