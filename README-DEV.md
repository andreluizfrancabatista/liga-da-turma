# Liga da turma: documentação técnica

Documentação para manter e desenvolver o jogo. O guia para professores é o [README.md](README.md); a arte e os
prompts estão no [SPRITES.md](SPRITES.md).

**Stack:** Python 3.13 com FastAPI, SQLAlchemy 2, Alembic, PostgreSQL 17, NumPy, pandas e scikit-learn no backend;
React 19, React Router e Vite na interface; biblioteca `liga` (pandas e requests) no Colab; Docker Compose e Nginx
na VPS.

## Arquitetura

```
Navegador -> Nginx do host -> 127.0.0.1:8096 -> web (Nginx + interface React)
                                                  | /liga-da-turma/api/
                                                  v
                                                api (FastAPI, 2 processos) -> banco (PostgreSQL 17)
```

O prefixo `/liga-da-turma/` é mantido em todo o caminho. O banco fica numa rede interna do Docker, sem porta no host.

| Pasta | Conteúdo |
|---|---|
| `backend/app/rotas/` | endpoints; cada rota que altera dados faz o próprio `commit` |
| `backend/app/servicos/` | regras do jogo, sem `commit` |
| `backend/app/simulacao/` | calendário, elencos, força e motor das partidas, sem acesso ao banco |
| `backend/app/modulos/` | catálogo e conteúdo dos módulos: `modulo.yaml` e `gerador.py` de cada um |
| `backend/app/dados/` | filtro de palavras, nomes dos clubes bots e dos jogadores, peças do escudo |
| `backend/app/cli.py` | administração das contas de professor e limpeza manual |
| `backend/app/estatisticas.py` | contagens anônimas enviadas ao Umami pelo servidor |
| `backend/app/servicos/limpeza.py` | retenção: exclusão automática de ligas arquivadas |
| `backend/migracoes/` | migrações Alembic |
| `frontend/src/paginas/` | telas |
| `frontend/src/telao/` | telão: `roteiro.js` (lógica da transmissão, testada) e `Telao.jsx` |
| `frontend/src/escudo/` | escudo em vetor, editor e `pecas.json` (lista de peças, igual à do backend) |
| `frontend/src/transmissao.jsx` | vinheta, letreiro de resultados e tabela animada |
| `frontend/public/arte/` | toda a arte do jogo (placeholders até a arte final chegar) |
| `sprites/` | lista da arte, gerador dos placeholders e do `SPRITES.md`, folhas de referência |
| `frontend/src/i18n/pt-BR.json` | todos os textos da interface |
| `frontend/src/estatisticas.js` | Umami no navegador, com aceite |
| `frontend/public/legal/` | política de privacidade e termos de uso (HTML estático) |
| `cliente/` | biblioteca `liga`, que os alunos instalam no Colab |
| `notebooks/` | um notebook-modelo por módulo, gerados por `gerar.py` |
| `deploy/` | trecho do Nginx do host, backup e restauração |

## Rodar localmente

Só precisa do Docker:

```bash
docker compose -f docker-compose.dev.yml up --build
```

- Jogo: http://localhost:5173/liga-da-turma/
- Documentação interativa da API: http://localhost:8000/liga-da-turma/api/v1/docs

O código é recarregado a cada alteração. Para criar um professor local:

```bash
docker compose -f docker-compose.dev.yml exec api python -m app.cli criar-professor --email eu@exemplo.com --nome "Eu"
```

### Notebook local

O Colab não alcança o seu `localhost`. Para testar uma aula inteira no computador, suba também o Jupyter:

```bash
docker compose -f docker-compose.dev.yml --profile notebook up --build
```

Abra http://localhost:8888/lab e o notebook do módulo. A biblioteca já vem instalada a partir da pasta `cliente/`. A
linha `%pip install` da primeira célula mostra um aviso enquanto o jogo não estiver no ar na VPS; pode ignorar. Se
mudar a biblioteca, reinicie esse serviço. Para receber notebooks novos, apague os antigos dentro do Jupyter antes.

## Testes

```bash
docker compose -f docker-compose.dev.yml run --rm api pytest   # API, contra um PostgreSQL real
cd frontend && npm ci && npm test                              # textos da interface
```

Os testes da API criam e apagam o próprio banco (`liga_teste`); o banco de desenvolvimento não é tocado.

## Modelo de dados

- `professor`: conta com senha (Argon2id).
- `liga`: pertence a um professor. `segredo` entra nas sementes dos geradores e nunca sai do servidor: como o código é
  público, quem tivesse o segredo conseguiria recalcular os gabaritos. Resetar a liga sorteia outro.
- `clube`: todos os clubes existem desde a criação da liga. Sem aluno vinculado, é um bot.
- `aluno`: ocupa exatamente um clube. Ao ser removido, seus dados são apagados e o clube volta a ser bot, com outro
  nome e a mesma campanha.
- `jogador`: elenco de 24 por clube, criado ao iniciar a liga. `propensao_oculta` nunca sai do servidor.
- `rodada`: módulo escolhido e quantas jornadas simula. O banco só aceita uma em andamento por liga.
- `partida`: já simulada. `temporada` 0 é a passada (sintética) e 1 é a liga. Eventos e estatísticas ficam em JSON.
- `pacote`: dados e tarefas de um aluno numa rodada. É criado no primeiro acesso e não muda mais, mesmo se o código dos
  geradores mudar. Pertence ao aluno, não ao clube: some quando ele é removido.
- `tabela_pacote`: um CSV do pacote, comprimido. `tarefa`: enunciado, gabarito e melhor resultado. `entrega`: cada envio.
- `decisao`: escolha e qualidade (oculta até a publicação). `relatorio`: texto, imagem, nota e comentário.
- `sessao`: logins abertos (12 horas). Guarda só o hash do valor do cookie.
- `limite_taxa`: contadores de tentativas, com chave em HMAC.

Situações da liga: `preparacao` -> `ativa` -> `encerrada`. Qualquer uma pode ir para `arquivada` e voltar.

O número de clubes só muda em `preparacao`. Nela, a liga cresce de 2 em 2 se faltar vaga. Ao iniciar, garante os bots
reservados. Depois disso, aluno novo assume um bot; sem bots livres, a API responde `liga_cheia`.

Rodada (de atividades) e jornada (de partidas) são coisas diferentes: uma rodada simula de 1 a 5 jornadas ao fechar.

### Nova migração

Altere `backend/app/modelos.py` e gere o arquivo:

```bash
docker compose -f docker-compose.dev.yml exec api alembic revision --autogenerate -m "o que mudou" --rev-id 0002
```

Revise o arquivo antes do commit. Na VPS, as migrações rodam sozinhas quando o container da API inicia.

## Rodadas e simulação

1. **Iniciar a liga** sorteia o calendário, cria os elencos e simula 30 jornadas da temporada passada.
2. **Abrir** escolhe o módulo. Enquanto está aberta, a rodada pode ser cancelada.
3. **Fechar** simula as partidas. Só o professor vê os resultados.
4. **Publicar** mostra os resultados à turma. A interface do aluno consulta `GET /aluno/rodada` a cada 5 segundos.

O calendário não é gravado: `calendario.confrontos(total, jornada)` calcula qualquer jornada, em ciclos de turno e
returno.

### Força e gols

`gols ~ Poisson(1,25 x exp(+-(0,10 + força do mandante - força do visitante)))`

- Força = 0,16 x qualidade da decisão (de -0,33 a 1; a neutra vale 0) + 0,04 x forma recente (de -1 a 1).
- Quem não decide, e os bots, jogam com qualidade 0.
- As constantes estão em `simulacao/forca.py`.

O motor sorteia finalizações, e cada uma vira gol com a sua probabilidade (xG). A soma segue a Poisson acima. Elenco,
cartões e lesões mudam quem participa dos lances, nunca a chance do clube.

Cada clube tem um perfil oculto, que aparece só nos dados: estilo de jogo e faixa de 15 minutos em que mais sofre
finalizações. Cada jogador tem uma propensão a lesões, que se soma à carga de jogos e à idade.

### Sementes

`sementes.derivar(segredo da liga, ...)` é um HMAC. A mesma semente com as mesmas entradas refaz a mesma partida. Se
mudar o que o motor produz, aumente `motor.VERSAO`: as partidas já gravadas não são recalculadas.

## Modo carreira

As regras estão no núcleo aprovado (`docs/NUCLEO-CARREIRA.md`). O código fica em `backend/app/carreira/`.

- Cada aluno tem um estadual (`universo.py`): escolhe o estado, e cada missão completa (todas as tarefas enviadas e
  o relatório corrigido pelo professor, ou o prazo encerrado sem relatório) joga 2 ou 3 rodadas no calendário dele,
  sempre com o XP da missão completo. Correções e reenvios depois disso valem para as rodadas seguintes. A posição vem do XP (`faixas.py`); elenco e dinheiro decidem placares, recordes e prêmios.
- O professor libera as missões (`missoes.py`) e encerra os prazos. A homologação fecha o semestre: relatório sem
  correção conta zero, as rodadas finais são jogadas, a Supercopa é sorteada e, depois disso, ninguém envia mais
  tarefas, relatórios ou scouting, o professor não corrige mais relatórios e o `supercopa_k` não muda.
- Marcas de novidade (`novidades.py`): Carreira (rodadas jogadas), Missões (missões liberadas) e Gestão (respostas do
  banco), comparadas com `aluno.vistos`, que guarda o que o aluno já viu.
- Banco (`banco.py`): o aluno pede um empréstimo com justificativa (um pedido por vez) e o professor aprova, com o
  valor pedido ou outro, ou recusa, na aba Carreiras. O dinheiro entra no extrato como "Empréstimo do banco" e não é
  cobrado de volta. Na mesma aba, "Ajustes" desfaz o último nível de um departamento e devolve o que o aluno pagou.
  Nada disso mexe no XP.
- Supercopa (`supercopa.py`): mata-mata entre os aprovados (60 XP ou mais), com P(A) = XP_A^k / (XP_A^k + XP_B^k) e
  `supercopa_k` de 1 a 3 nas configurações (padrão 2). As maiores notas recebem as folgas. O sorteio fica em
  `liga.configuracoes["supercopa"]` e não muda mais. O aluno e o telão (`/professor/ligas/:id/supercopa`) não veem
  as notas nem as chances; o professor vê.

## Tarefas, decisão e XP

- **Aquecimento (`aq`):** sorteado entre os módulos já publicados na liga. As suas tabelas têm o prefixo `aq_`. Ficam
  de fora as previsões e as variações com `revisao: false` (validação cruzada ou vários ajustes: longas para 10 minutos
  e caras para o servidor).
- **Variações:** cada tarefa sorteia uma que o aluno ainda não viu. Se a pergunta não tem resposta única com os dados
  dele, outra é sorteada.
- **Gabarito:** calculado sobre o CSV relido, como ele chega ao Colab. A sujeira opcional entra depois e pode ser
  desfeita por completo, então não muda o gabarito.
- **Decisão:** liberada quando as tarefas em `decisao.precisa` têm algum envio, certo ou errado. A qualidade compara a
  escolha com a melhor possível (1) e com a do técnico auxiliar (0).
- **XP:** regras em `servicos/xp.py`. O valor do módulo é copiado para a rodada ao abrir. Nada depende da classificação.
- **Imagem do relatório:** conferida, reduzida a 1600 pixels e regravada em WebP, sem metadados. Fica no banco, e por
  isso entra no backup e é apagada junto com o relatório.

### Criar módulos e variações

Para uma **variação nova**, acrescente em `backend/app/modulos/<modulo>/`:

1. em `modulo.yaml`, a entrada em `variacoes`, com `tarefa`, `tabelas`, `tipo`, `titulo`, `enunciado` e `dicas`. Use
   `[[tabela]]` no lugar do nome da tabela e `{chave}` para os valores de `Gabarito.textos`;
2. em `gerador.py`, uma função com o mesmo nome, que recebe `(dados, rng)` e devolve um `Gabarito`. Lance `Indefinida`
   se não houver resposta única. Em `erros_comuns`, liste respostas erradas típicas e a explicação de cada uma;
3. em `backend/tests/test_missoes_mercado.py`, a solução em `SOLUCOES`, escrita como um aluno faria. O teste a compara
   com o gabarito em 12 conjuntos de dados, com e sem sujeira, e exige que a variação valha em pelo menos 8. Nas
   previsões, a solução precisa chegar a 90% do XP. O nome da variação não pode repetir entre módulos.

Os dados das missões 2 a 14 vêm da base de jogadores do mercado (`app/modulos/mercado.py`): cada pacote sorteia de 400
a 600 jogadores, com a camada pública (cadastro e temporadas). A camada verdadeira (nota, potencial e propensão a
lesão) fica no `oculto` e é com ela que as tarefas de modelo conferem as previsões. Os módulos não têm decisão da
rodada (`decisao: {precisa: []}`): no modo carreira, o resultado vem do XP.

Opções do módulo no `modulo.yaml`:

- `ja_vem_sujo: true` quando os dados já vêm sujos: a opção "incluir sujeira" não acrescenta nada.
- `aceita_sujeira: false` quando a resposta depende da ordem das linhas (separação treino e validação, árvores, K-means: missões
  2, 3 e 8 a 14). A sujeira embaralha a tabela, então o módulo a ignora, e a tela do professor avisa.

| Tipo | Opções em `correcao` |
|---|---|
| `numero` | `tolerancia` |
| `categoria` | nenhuma; ignora maiúsculas e acentos |
| `lista` | `tolerancia`; a ordem sempre conta |
| `tabela` | `chave` (coluna que identifica a linha) e `tolerancia` |
| `previsoes` | `chave` (coluna de identificação do teste) |

### Tarefas de previsão

No estilo Kaggle: o aluno recebe o treino com o alvo e o teste sem ele, e envia uma lista de previsões na ordem do
teste (ou um DataFrame com a `chave` e uma coluna de previsões). O servidor nunca executa o código do aluno.

- O gerador monta o gabarito com `metricas.gabarito(...)`: rótulos ocultos, previsões de um baseline (a média, ou o
  mesmo valor para todos) e de um modelo de referência treinado no servidor.
- O teste é dividido em duas metades sorteadas. A mensagem mostra a métrica da metade pública; o XP sai da privada.
- XP: 20% abaixo do baseline, 40% ao igualá-lo e, daí, em linha reta até 100% no modelo de referência
  (`modulos/metricas.py`). A tarefa conta como concluída a partir do baseline.
- Tabelas de teste levam `limpa: true` no `modulo.yaml`: a opção "incluir sujeira" não mexe nelas.
- Previsões nunca entram no aquecimento.
- As previsões conferem com a verdade do jogo: lesão séria na próxima temporada (missão 8, pela propensão), potencial
  dos jovens (missão 11) e rendimento dos alvos (missão 13, pela nota verdadeira). `mercado.gabarito_previsoes` só
  aceita o sorteio quando o modelo de referência ganha do baseline nas duas metades.
- Missão 13 (PyCaret): a comparação de modelos é conferida com o `cross_val_score` do scikit-learn, e as previsões
  pelo resultado. O servidor não instala o PyCaret; o notebook instala a versão 4.0.0a8 (`pip install --pre`), que
  roda no Python 3.13 do Colab.

Um **módulo novo** precisa também de: entrada em `XP_PADRAO` (`modulos/__init__.py`), `modulos.<id>` no `pt-BR.json`,
funções `gerar(contexto)` e `decisao(dados)` no gerador e o notebook em `notebooks/gerar.py`. O módulo aparece para o
professor assim que a pasta tiver um `modulo.yaml`.

### Biblioteca e notebooks, sem quebrar turmas em andamento

- O container web monta o pacote de `cliente/` e o serve em `/liga-da-turma/cliente/`. Ao publicar uma mudança, aumente
  `version` em `cliente/pyproject.toml` e `__version__`.
- Cada aluno tem a própria cópia do notebook. Por isso, não mude nem remova funções da biblioteca ou campos das rotas
  `/colab`: só acrescente. Se for inevitável, aumente `VERSAO_API` (cliente) e `VERSAO_MINIMA` (servidor), e a
  biblioteca pedirá para reinstalar.
- O botão "Abrir no Colab" usa a branch `main`. Mudou `notebooks/gerar.py`? Rode `python notebooks/gerar.py` e faça o
  commit dos `.ipynb`.

## Identidade visual, arte e telão

A interface imita uma transmissão esportiva da emissora fictícia Rede Meia-Lua (narrador Tonico Lance, comentarista
Alice). Paleta e tipografia ficam em variáveis no início de `frontend/src/estilo.css`; a paleta é a mesma do
guia de estilo do `SPRITES.md`.

**Arte.** Cada imagem é referenciada por `arte('caminho')` ou `<Arte caminho=... largura=... altura=...>`
(`frontend/src/arte.jsx`), sempre em `/liga-da-turma/arte/`. Para trocar um placeholder pela arte final, basta
substituir o arquivo com o mesmo nome. O Nginx do container serve essa pasta com `Cache-Control: no-cache`, então o
navegador pega a arte nova sem limpar o cache. Para acrescentar uma arte: inclua em `sprites/lista.py`, rode
`python sprites/gerar.py` (cria o placeholder e atualiza o `SPRITES.md`; nunca sobrescreve arte de verdade) e use
o caminho no código.

**Escudo.** Forma e padrão são desenhados em SVG com as cores do clube (`escudo/Escudo.jsx`). O símbolo é uma imagem
branca com fundo transparente usada como máscara, por isso pode ter qualquer cor. A escolha fica em `clube.escudo`
(JSON com `forma`, `padrao`, `simbolo`, `cor_simbolo`). As listas de peças existem no backend
(`app/dados/escudos.py`, para validar) e no frontend (`escudo/pecas.json`); um teste confere que são iguais.

**Telão.** `/liga-da-turma/professor/ligas/<id>/telao`, aberto pelo botão "Transmitir no telão" no painel de
rodadas. Usa `GET ligas/<id>/telao`: a rodada fechada que espera publicação (ou a última publicada, como reprise),
as partidas com os lances que valem narração e a classificação antes e depois. O roteiro (`telao/roteiro.js`) é uma
sequência de blocos: abertura, cada jornada com o relógio de 0 a 90 e uma pausa por gol, o fim de cada jornada com
os números da comentarista e, por último, a tabela animada com o botão de publicar. Ritmo em `SEGUNDOS_POR_MINUTO` e
`PAUSA`; as falas do narrador ficam em `telao.narracao` no `pt-BR.json` (a quantidade de variantes de cada uma está
em `FALAS`, e um teste confere).

**Vinheta e letreiro.** A vinheta de abertura de rodada aparece uma vez por rodada em cada navegador (guardado no
`localStorage`). A tabela de classificação anima as posições quando chegam jornadas novas desde a última visita.
Tudo respeita a preferência do sistema por menos movimento.

## API

Prefixo `/liga-da-turma/api/v1`. Erros vêm como `{"erro": "<codigo>", "detalhes": {...}}`. Os códigos ficam em
`backend/app/erros.py`, o texto de cada um em `erros.<codigo>` do `pt-BR.json`, e um teste confere se nenhum falta.

| Quem | Rotas |
|---|---|
| Professor | `POST /professor/login`, `/professor/logout`; `GET /professor/eu`; `GET, POST /ligas`; `GET, PATCH, DELETE /ligas/{id}`; `POST /ligas/{id}/` + `ativar`, `encerrar`, `arquivar`, `desarquivar`, `codigo`, `duplicar`, `resetar`; `GET /ligas/{id}/exportar.csv`; `GET, POST /ligas/{id}/rodadas`; `POST /ligas/{id}/rodadas/{numero}/fechar`, `/publicar`; `DELETE /ligas/{id}/rodadas/{numero}`; `GET /ligas/{id}/campeonato`, `/partidas/{id}`, `/telao`; `GET /ligas/{id}/rodadas/{numero}/entregas`, `/relatorios`, `/relatorios/{id}/imagem`, `/xp`; `PUT /ligas/{id}/relatorios/{id}`; `PATCH, DELETE /alunos/{id}`; `POST /alunos/{id}/pin` |
| Aluno | `POST /entrar`, `/aluno/login`, `/aluno/logout`; `GET /aluno/meus-dados` (cópia em JSON); `GET /aluno/estado`, `/aluno/rodada`, `/aluno/campeonato`, `/aluno/partidas/{id}`, `/aluno/elenco`; `PUT /aluno/clube`, `/aluno/pin`; `GET, POST /aluno/token`; `GET /aluno/atividade`, `/aluno/progresso`; `PUT /aluno/decisao`, `/aluno/relatorio`; `PUT, DELETE /aluno/relatorio/imagem`; `GET /aluno/relatorios/{id}/imagem` |
| Público | `GET /saude`; `GET /estatisticas` (configuração do Umami para o navegador) |
| Colab | `GET /colab/eu`, `/colab/rodada`, `/colab/dados/{nome}`; `POST /colab/dicas/{codigo}`, `/colab/entregas/{codigo}`, com `Authorization: Bearer <token>` |

## Segurança

- **Sessão:** cookie `HttpOnly`, `Secure`, `SameSite=Strict`. Alterações feitas com cookie exigem o cabeçalho `X-Liga: 1`.
- **Token do Colab:** calculado com HMAC a partir do aluno, de um número de versão e da `CHAVE_SECRETA`. Não fica no
  banco. Gerar outro aumenta a versão e invalida o anterior.
- **Limites de tentativas** (por 15 minutos): 10 PINs por aluno; 10 senhas por e-mail e IP. Os limites só por IP são
  folgados, porque uma turma inteira costuma sair pelo mesmo endereço. "Novo PIN" também desbloqueia o aluno.
- **CORS:** nenhuma origem é liberada. O Colab chama a API pelo Python, que não depende disso.
- **Nome do aluno:** só aparece para o professor e para o próprio aluno.

- **Entradas:** todo corpo de requisição é validado (campos desconhecidos são recusados, todo texto tem tamanho
  máximo, sem `\u0000` nem NaN). Imagens: até 5 MB, conferidas pelo conteúdo e reconvertidas para WebP (os
  metadados do original são descartados).
- **Envios:** limites também para entregas do Colab, decisões, relatórios, imagens e cópia dos dados.
- **Cabeçalhos:** CSP restrita (scripts só do próprio site e do Umami), `nosniff`, `X-Frame-Options: DENY`,
  `Referrer-Policy` e `Permissions-Policy`, em `frontend/nginx/cabecalhos.conf`.
- **Segredos:** só no `.env` da VPS (nunca no Git); o `.env.example` versionado mostra o que preencher.
- **Memória:** teto de 1 GB para a API; logs dos contêineres com rotação (3 arquivos de 1 MB).

O filtro de nomes fica em `backend/app/dados/palavras.py`.

## Privacidade e retenção

As páginas ficam em `frontend/public/legal/` (`privacidade.html` e `termos.html`), servidas em
`/liga-da-turma/legal/`. Ao mudar o que o jogo guarda, atualize a política e a versão no topo dela.

- **Retenção:** a API apaga sozinha, a cada 6 horas, as ligas arquivadas há mais de `RETENCAO_ARQUIVADAS_DIAS` dias
  (padrão 365, no `.env`), além de sessões e contadores vencidos. Só um processo faz isso de cada vez (trava
  `pg_try_advisory_xact_lock`). Para aplicar na hora:
  `docker compose exec api python -m app.cli limpar`. Se mudar o prazo, mude também o texto da política.
- **Cópia dos dados:** `GET /aluno/meus-dados` monta um JSON com tudo o que é do aluno, sem gabaritos e sem a
  qualidade das decisões. Ao criar um dado novo do aluno, inclua-o aí.
- **Exclusão a pedido:** o professor remove o aluno (aba Alunos), o que apaga entregas, decisões e relatórios. As
  cópias de segurança guardam os dados por mais 14 dias.

## Estatísticas (Umami)

Tudo desligado enquanto `UMAMI_WEBSITE_ID` estiver vazio no `.env`. Para ligar: no painel do Umami
(https://stats.andrebatista.dev.br), crie o site "Liga da turma" com o domínio `andrebatista.dev.br`, copie o
Website ID para o `.env` e rode `docker compose up -d`.

- **No navegador** (`frontend/src/estatisticas.js`): o script só é carregado depois do aceite no aviso, e nunca se o
  navegador pede para não rastrear. A escolha fica no `localStorage` com a versão da política (`VERSAO_POLITICA`);
  aumentar a versão faz todos serem perguntados de novo. O rodapé liga e desliga. Eventos: `liga_criada`,
  `rodada_aberta` e `rodada_fechada` (com o módulo), `decisao_tomada`, `relatorio_enviado`, `telao_iniciado`.
- **No servidor** (`backend/app/estatisticas.py`): os envios do Colab não passam pelo navegador, então a API conta
  `tarefa_enviada` e `tarefa_correta` (com o módulo e o código da tarefa) e envia ao Umami em segundo plano, sem o
  IP do aluno.
- Nenhum evento leva nome, clube, código da liga ou texto digitado. Um teste confere isso nos eventos do servidor.

## Textos (i18n)

Todos os textos da interface ficam em `frontend/src/i18n/pt-BR.json`, acessados por `t('grupo.chave', valores)`.
Um teste confere se toda chave usada no código existe, e se as falas do narrador do telão batem com `FALAS`. Os
enunciados e as dicas das tarefas ficam nos `modulo.yaml`; as mensagens da biblioteca do Colab, em
`cliente/liga/_api.py`. Para outro idioma, crie `en.json` com as mesmas chaves e escolha o arquivo em
`frontend/src/i18n/index.js`.

## Instalação na VPS

### 1. Porta

```bash
ss -ltnp | grep ':8096 '   # sem resposta = livre
```

Se estiver ocupada, troque `8096` no `docker-compose.yml` e no trecho do Nginx, pelo repositório.

### 2. Código, .env e containers

```bash
git clone https://github.com/andreluizfrancabatista/liga-da-turma.git
cd liga-da-turma
(umask 077; cp .env.example .env)
sed -i "s/^POSTGRES_PASSWORD=$/&$(openssl rand -hex 32)/; s/^CHAVE_SECRETA=$/&$(openssl rand -hex 32)/" .env
docker compose up -d --build
docker compose ps          # os três devem aparecer como "healthy"
curl -s http://127.0.0.1:8096/liga-da-turma/api/v1/saude   # {"ok":true}
```

Guarde uma cópia do `.env` fora da VPS. Não troque `POSTGRES_PASSWORD` depois: ela só é lida na criação do banco.

Memória: a API usa uns 700 MB com 2 processos e tem teto de 1 GB (`mem_limit` no `docker-compose.yml`): se passar
disso, só a Liga é reiniciada. Se `free -h` mostrar pouca memória livre, acrescente `API_PROCESSOS=1`
ao `.env` (economiza uns 250 MB; uma turma ainda é atendida) e rode `docker compose up -d`.

Na abertura de uma rodada, cada processo gera um pacote por vez, em fila. Medido com 38 alunos ao mesmo tempo, em 2
núcleos: no módulo mais pesado (10), metade recebeu o pacote em até 7 s e o último em 16 s; nos demais, até 12 s. O
site continua respondendo durante a fila. Depois do primeiro acesso, o pacote fica no banco.

### 3. Conta de professor

```bash
docker compose exec api python -m app.cli criar-professor --email seu@email --nome "Seu Nome"
```

A senha é pedida sem aparecer na tela (mínimo de 10 caracteres). Outros comandos: `trocar-senha`,
`desativar-professor`, `reativar-professor` (todos com `--email`) e `listar-professores`.

### 4. Nginx do host

```bash
sudo cp /etc/nginx/sites-available/andrebatista ~/andrebatista.nginx.bak
grep -n '(?!/' /etc/nginx/sites-available/andrebatista      # mostra a regex atual e a linha
sudo nano /etc/nginx/sites-available/andrebatista
```

1. Cole o conteúdo de `deploy/nginx-host-snippet.conf` dentro do `server` da porta 443, junto às outras aplicações.
2. Na regex de cache, acrescente `(?!/liga-da-turma/)` logo depois das exceções que já existem, sem apagar nenhuma.

```bash
grep -n 'liga-da-turma' /etc/nginx/sites-available/andrebatista   # o trecho e a regex
sudo nginx -t && sudo systemctl reload nginx
curl -sI https://andrebatista.dev.br/liga-da-turma/ | head -1      # 200
```

Para desfazer: `sudo cp ~/andrebatista.nginx.bak /etc/nginx/sites-available/andrebatista` e recarregue.

## Atualização

```bash
cd liga-da-turma
deploy/backup.sh
git pull
docker compose up -d --build
docker compose ps
```

Se a API não ficar saudável: `docker compose logs --tail 50 api`.

## Backup e restauração

```bash
deploy/backup.sh                                # grava em /var/backups/liga-da-turma e guarda 14 dias
deploy/testar-restauracao.sh <arquivo.dump>     # restaura num banco temporário, sem tocar no jogo
deploy/restaurar.sh <arquivo.dump>              # substitui o banco do jogo (pede confirmação e faz cópia antes)
```

Diário, às 3h15, no `crontab -e` do root (ajuste o caminho do projeto):

```
15 3 * * * /root/liga-da-turma/deploy/backup.sh >> /var/log/liga-da-turma-backup.log 2>&1
```

As cópias ficam na própria VPS: baixe uma de vez em quando. Elas contêm nomes de alunos. Teste a restauração uma vez
por semestre.
