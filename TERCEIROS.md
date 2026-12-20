# Componentes de terceiros

O código em `frontend/src/`, `backend/app/`, `cliente/` e `notebooks/` foi escrito para o projeto e está sob a
[licença MIT](LICENSE). Os componentes de terceiros são estes:

| Componente | Onde | Licença | Recebe dados de quem joga? |
|---|---|---|---|
| React, React DOM e React Router | interface (`frontend/`) | MIT | Não: rodam no navegador |
| Fontes Barlow e Barlow Condensed (pacotes `@fontsource`) | interface, servidas pelo próprio jogo | SIL Open Font License 1.1 | Não |
| FastAPI, Starlette, Pydantic, Uvicorn | API (`backend/`) | MIT e BSD-3-Clause | Sim: é o servidor do jogo, na VPS do autor |
| SQLAlchemy, Alembic, psycopg | acesso ao banco | MIT e LGPL-3.0 (psycopg) | Sim, dentro do servidor |
| PostgreSQL (imagem Docker `postgres:17-alpine`) | banco de dados | PostgreSQL License | Sim: guarda os dados do jogo, na VPS do autor |
| argon2-cffi | hash de senhas e PINs | MIT | Sim, dentro do servidor |
| NumPy, pandas, scikit-learn | geração dos dados e gabaritos | BSD-3-Clause | Não: trabalham com dados fictícios |
| Pillow | conversão das imagens dos relatórios | MIT-CMU (HPND) | Sim: as imagens anexadas, dentro do servidor |
| PyYAML, python-multipart, tzdata | configuração, envio de arquivos, fuso horário | MIT, Apache-2.0 | Não |
| Nginx (imagem Docker `nginx:alpine`) | servidor web do container | BSD-2-Clause | Recebe as requisições HTTP normais (IP, navegador); os logs ficam na VPS do autor |
| Umami (instância própria em stats.andrebatista.dev.br) | não faz parte deste repositório; o site só carrega o script depois do aceite | MIT | Sim, só depois do aceite: páginas visitadas, eventos, navegador, sistema, tela, idioma e país (o IP não é guardado). O servidor envia contagens dos envios do Colab, sem dados pessoais |
| requests | biblioteca `liga`, no Colab do aluno | Apache-2.0 | Não: roda no Colab |
| Google Colab | onde o aluno resolve as tarefas | termos do Google | Sim: é um serviço do Google, usado com a conta Google do aluno |
| PyCaret (no notebook do módulo 12) | Colab do aluno | MIT | Não: roda no Colab |

Ferramentas usadas só no desenvolvimento (não vão para o servidor): Vite, Node.js (testes), pytest, Ruff,
Playwright (capturas de tela, não versionado) e Python com Pillow (`sprites/gerar.py`).

**Arte:** personagens, cenários, logos e ícones foram gerados com o Gemini (Google), a partir de prompts do autor
(`SPRITES.md`), e ajustados com `sprites/gerar.py`.

**Código e documentação:** escritos com o apoio do Claude (Anthropic), sob especificação e revisão do autor.
