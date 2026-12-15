# Liga da turma: documentação técnica

Cobre o que existe hoje (etapas 1 e 2). Cada etapa acrescenta a sua parte.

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
| `backend/app/modulos.py` | lista dos módulos, na ordem sugerida |
| `backend/app/dados/` | filtro de palavras, nomes dos clubes bots e dos jogadores |
| `backend/app/cli.py` | administração das contas de professor |
| `backend/migracoes/` | migrações Alembic |
| `frontend/src/paginas/` | telas |
| `frontend/src/i18n/pt-BR.json` | todos os textos da interface |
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
- Até a etapa 3, `campeonato._qualidades` devolve 0 para todos.
- As constantes estão em `simulacao/forca.py`.

O motor sorteia finalizações, e cada uma vira gol com a sua probabilidade (xG). A soma segue a Poisson acima. Elenco,
cartões e lesões mudam quem participa dos lances, nunca a chance do clube.

Cada clube tem um perfil oculto, que aparece só nos dados: estilo de jogo e faixa de 15 minutos em que mais sofre
finalizações. Cada jogador tem uma propensão a lesões, que se soma à carga de jogos e à idade.

### Sementes

`sementes.derivar(segredo da liga, ...)` é um HMAC. A mesma semente com as mesmas entradas refaz a mesma partida. Se
mudar o que o motor produz, aumente `motor.VERSAO`: as partidas já gravadas não são recalculadas.

## API

Prefixo `/liga-da-turma/api/v1`. Erros vêm como `{"erro": "<codigo>", "detalhes": {...}}`. Os códigos ficam em
`backend/app/erros.py`, o texto de cada um em `erros.<codigo>` do `pt-BR.json`, e um teste confere se nenhum falta.

| Quem | Rotas |
|---|---|
| Professor | `POST /professor/login`, `/professor/logout`; `GET /professor/eu`; `GET, POST /ligas`; `GET, PATCH, DELETE /ligas/{id}`; `POST /ligas/{id}/` + `ativar`, `encerrar`, `arquivar`, `desarquivar`, `codigo`, `duplicar`, `resetar`; `GET /ligas/{id}/exportar.csv`; `GET, POST /ligas/{id}/rodadas`; `POST /ligas/{id}/rodadas/{numero}/fechar`, `/publicar`; `DELETE /ligas/{id}/rodadas/{numero}`; `GET /ligas/{id}/campeonato`, `/partidas/{id}`; `PATCH, DELETE /alunos/{id}`; `POST /alunos/{id}/pin` |
| Aluno | `POST /entrar`, `/aluno/login`, `/aluno/logout`; `GET /aluno/estado`, `/aluno/rodada`, `/aluno/campeonato`, `/aluno/partidas/{id}`, `/aluno/elenco`; `PUT /aluno/clube`, `/aluno/pin`; `GET, POST /aluno/token` |
| Colab | `GET /colab/eu` com `Authorization: Bearer <token>` |

## Segurança

- **Sessão:** cookie `HttpOnly`, `Secure`, `SameSite=Strict`. Alterações feitas com cookie exigem o cabeçalho `X-Liga: 1`.
- **Token do Colab:** calculado com HMAC a partir do aluno, de um número de versão e da `CHAVE_SECRETA`. Não fica no
  banco. Gerar outro aumenta a versão e invalida o anterior.
- **Limites de tentativas** (por 15 minutos): 10 PINs por aluno; 10 senhas por e-mail e IP. Os limites só por IP são
  folgados, porque uma turma inteira costuma sair pelo mesmo endereço. "Novo PIN" também desbloqueia o aluno.
- **CORS:** nenhuma origem é liberada. O Colab chama a API pelo Python, que não depende disso.
- **Nome do aluno:** só aparece para o professor e para o próprio aluno.

O filtro de nomes fica em `backend/app/dados/palavras.py`.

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
