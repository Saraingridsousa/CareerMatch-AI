# CareerMatch AI

> Seu próximo passo começa aqui.

Candidate-first career development assistant. MVP em português.

## Funcionalidades
- Importação de currículo PDF digital ou texto.
- Comparação com descrição de vaga e evidências de competências.
- Índice ponderado e exportação JSON.
- Exemplo fictício e coach Gemini opcional.

## Executar
Python 3.10+.

```bash
python -m venv .venv
# Ative o ambiente virtual antes de instalar:
pip install -r requirements.txt
streamlit run app.py
```

## IA opcional
Defina GEMINI_API_KEY e GEMINI_MODEL no ambiente do servidor. Nunca publique a chave. O coach envia somente nomes de competências do catálogo e status, mediante consentimento.

## Método e limites
Reconhecimento lexical com aliases e índice ponderado transparente. Não usa embeddings ainda. Não identifica proficiência, negações ou todos os requisitos. PDF digital somente, sem OCR. Não é ferramenta de triagem de candidatos. Não há banco de dados ou persistência intencional. Para implantação pública, revisar privacidade, logs, limites de uso e segurança de arquivos.

## Testes
`python -m unittest -v`

## Roadmap
Embeddings multilíngues e avaliação com dados anotados; extração estruturada de requisitos; interface React/FastAPI; otimizador de currículo; entrevistas e acompanhamento de candidaturas.
