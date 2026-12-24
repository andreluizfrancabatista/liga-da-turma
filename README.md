# Liga da turma

Um jogo multiplayer para a disciplina de Ciência de Dados. Cada aluno é o cientista de dados de um clube de futebol
fictício, numa liga formada pela turma. Toda semana, o professor abre uma **rodada** com um módulo de conteúdo
(limpeza, visualização, regressão, árvores, agrupamento...). Com os dados do próprio clube, o aluno resolve tarefas
no **Google Colab**, toma uma **decisão** para o clube e escreve um **relatório** curto ao técnico. Ao fechar a
rodada, o jogo simula as partidas, e as decisões bem fundamentadas ajudam o time em campo.

**Jogar:** https://andrebatista.dev.br/liga-da-turma/

Os alunos entram pelo navegador, com o código da liga, sem cadastro de e-mail. O professor precisa de uma conta:
peça ao autor pelo e-mail andre.iftm@gmail.com.

---

## O que o jogo é, e o que não é

**A Liga da turma é:**

- uma prática semanal de Ciência de Dados com Python (pandas, scikit-learn e, no fim, PyCaret), com tarefas
  **corrigidas na hora**: o aluno envia a resposta pelo Colab e recebe o retorno em segundos, sem a resposta pronta;
- um contexto que dá sentido às análises: o dado é do **seu** clube, a decisão muda o jogo da semana e o relatório
  vai para um técnico que não entende de estatística;
- um jogo em que **velocidade não conta**: vale a melhor entrega, errar não tira nada e a rodada fica aberta até o
  professor fechar, então quem faltou ou não terminou entrega em casa;
- uma ferramenta de acompanhamento: o painel mostra quem entregou o quê, o XP de cada aluno, uma nota sugerida e os
  relatórios para corrigir com uma rubrica de 0 a 3;
- um complemento à aula expositiva: o pacote de cada rodada foi pensado para **60 minutos** de atividade.

**A Liga da turma não é:**

- um curso completo: os módulos praticam o que o professor explicou; a teoria fica com a aula;
- um ambiente de programação: o código do aluno roda no Colab, e o jogo nunca executa código enviado;
- um avaliador de gráficos ou de texto: gráficos vão anexados ao relatório e quem corrige é o professor;
- uma simulação de futebol realista: o campeonato é um pano de fundo. A diferença que uma boa decisão faz é
  real, mas limitada, e a sorte também joga.

---

## Para quem e quanto tempo

- **Público:** graduação em Ciência da Computação e áreas afins, em disciplinas de Ciência de Dados, Aprendizado de
  Máquina ou Inteligência Artificial.
- **Pré-requisito:** Python básico (variáveis, listas, funções, laços). O primeiro módulo começa no `pandas`; os
  notebooks trazem um quadro com os comandos de cada módulo.
- **Ritmo:** uma rodada por semana, numa aula de 60 minutos depois da parte expositiva. Os 13 módulos cabem num
  semestre, e nada impede repetir ou pular.
- **Equipamento:** computador com navegador e uma conta Google para o Colab. A tela do clube funciona no celular;
  as tarefas, só no computador.
- **Tamanho da turma:** ligas de 4 a 60 clubes (padrão: 20). As vagas que sobram ficam com clubes controlados pelo
  jogo (bots), que entram em campo como qualquer outro.
- **Idioma:** português.

---

## Como é uma aula de 60 minutos

| Tempo | O que acontece | Onde |
|---|---|---|
| Antes da aula | O professor fecha a rodada anterior e, se quiser, projeta o fechamento no **telão** | painel do professor |
| 0 a 5 min | O professor abre a rodada do módulo do dia | painel |
| 5 a 15 min | **Aquecimento:** uma tarefa curta de revisão de um módulo já visto pela liga (não aparece na primeira rodada) | Colab |
| 15 a 45 min | **Tarefas do módulo:** três tarefas (t1, t2, t3), com dados novos do clube | Colab |
| 45 a 50 min | **Decisão do clube:** escalação, tática, quem poupar, formação... Liberada depois do envio das tarefas que a fundamentam | site |
| 50 a 60 min | **Relatório ao técnico:** texto curto, com gráfico anexado se quiser | site |
| Até a aula seguinte | Quem não terminou continua em casa. A rodada só fecha quando o professor fechar | Colab e site |

O site do aluno acompanha os envios do Colab em tempo quase real: a tarefa vira "concluída", o XP sobe e a decisão
é liberada sem recarregar a página.

**Sugestão de fechamento:** comece a aula seguinte pelo telão. Ver o próprio clube em campo, com narração e gols, é
o melhor momento para comentar as decisões da semana. Publique os resultados no fim da transmissão.

---

## Passo a passo do aluno

1. **Entrar na liga:** em https://andrebatista.dev.br/liga-da-turma/, clique em "Entrar numa liga", informe o código
   que o professor passou, escolha o nome do clube, informe o próprio nome (só o professor vê) e crie um PIN de 6
   números. Para voltar depois: código da liga, nome do clube e PIN.
2. **Montar o clube:** em "Meu clube", escolha as cores e monte o escudo (forma, padrão e símbolo).
3. **Copiar o token:** em "Meu clube", "Mostrar token". É a chave do Colab: não deve ser compartilhada. Se vazar, o
   aluno gera outro na hora.
4. **Abrir no Colab:** na aba "Rodada", o botão "Abrir no Colab" leva ao notebook do módulo. A primeira célula
   instala a biblioteca `liga` e pede o token.
5. **Resolver e enviar:** no notebook, `liga.tarefas()` lista as tarefas, `liga.dados("tabela")` traz os dados,
   `liga.enunciado("t1")` mostra o enunciado e `liga.enviar("t1", resposta)` corrige na hora. `liga.dica("t1")`
   mostra uma dica por vez.
6. **Decidir:** de volta ao site, a decisão do clube aparece liberada. Ela pode ser mudada até a rodada fechar.
7. **Relatar:** escreva ao técnico o que descobriu e o que recomenda, em poucas linhas e sem jargão. Um gráfico pode
   ir anexado (PNG ou JPG, até 5 MB).

O aluno vê o próprio XP e nível, a classificação, os resultados de cada partida (com lances e números), o elenco do
clube com as lesões e, no rodapé, os resultados da última jornada.

---

## Criar e gerenciar ligas

Uma **liga** é uma turma num semestre. Um professor pode ter várias ao mesmo tempo, cada uma com o seu código.

- **Criar:** no painel, "Nova liga", com nome (por exemplo, "Ciência de Dados 2027/1 - Turma A") e tamanho. Passe o
  código para a turma. Enquanto a liga está "em preparação", os alunos entram e cuidam da identidade do clube.
- **Iniciar:** quando a turma tiver entrado, "Iniciar liga". O jogo cria os elencos, o calendário e uma **temporada
  passada** fictícia, para que todos os módulos tenham dados desde a primeira aula. Depois de iniciada, o tamanho não
  muda: quem chega atrasado assume um clube bot.
- **Alunos:** na aba "Alunos", o professor vê nome, clube, entrada e último acesso; pode corrigir o nome, renomear o
  clube, gerar um PIN novo para quem esqueceu e remover um aluno (o clube volta a ser bot, e os dados do aluno são
  apagados).
- **Código:** "Trocar código" invalida o anterior, também para o login de quem já entrou.
- **Novo semestre:** "Duplicar para outro semestre" cria uma liga com as mesmas configurações e a tabela de XP, sem
  alunos.
- **Resetar progresso:** volta a liga para "em preparação" e apaga rodadas, resultados, entregas e XP. Dá para manter
  os alunos, os clubes e os PINs (útil depois de um teste com a turma).
- **Encerrar:** fim do semestre. Ninguém mais entra e não há novas rodadas; os alunos ainda consultam a classificação
  final, o campeão e o próprio XP. Exporte o CSV com as notas.
- **Arquivar:** tira a liga da lista principal e corta o acesso dos alunos. Ligas arquivadas são **excluídas
  automaticamente depois de 365 dias**; a data aparece na lista.
- **Excluir:** apaga tudo na hora. O jogo pede o nome da liga e oferece o CSV antes.

---

## Escolher os módulos

- **Ordem sugerida ou livre:** o painel marca o próximo módulo da ementa como "sugerido", mas qualquer módulo pode
  ser aberto a qualquer momento. Os módulos são **independentes**: um módulo de modelagem aberto na primeira aula
  entrega dados prontos para modelar.
- **Repetir:** cada repetição traz dados novos e outras variações das tarefas (cada módulo tem 4 variações por
  tarefa) e rende XP de novo. É uma boa forma de revisar antes da prova.
- **Pular:** nenhum módulo depende de outro. O aquecimento só revisa módulos já rodados naquela liga.
- **Incluir sujeira nos dados:** ao abrir a rodada, o professor pode misturar limpeza a qualquer módulo: linhas
  repetidas, espaços sobrando e números com vírgula decimal. O módulo 1 já vem sujo, e os módulos 8 a 11 ignoram a
  opção (os modelos dependem da ordem das linhas).
- **Partidas por rodada:** ao fechar, de 1 a 5 partidas por clube (normalmente 1). Mais partidas fazem o campeonato
  andar mais rápido, por exemplo para recuperar semanas sem aula.
- **Cancelar:** abriu o módulo errado? "Cancelar rodada" desfaz a abertura.

---

## Os módulos e o que cada um avalia

Cada módulo tem três tarefas (t1, t2 e t3) e uma decisão. Os dados vêm do clube do aluno e, muitas vezes, do
**próximo adversário**, que pode ser o clube de um colega.

| # | Módulo | As tarefas avaliam se o aluno consegue... | Decisão do clube | XP |
|---|---|---|---|---|
| 1 | Primeiro contato e Limpeza I | carregar e inspecionar dados; achar duplicatas e ausentes; tratar tipos; entregar uma tabela limpa | corrigir o cadastro do elenco para liberar a escalação | 60 |
| 2 | Limpeza II e Estatística descritiva | tratar outliers (z-score); juntar fontes; calcular média, mediana, moda, desvio-padrão, assimetria e curtose | escolher os cobradores de pênalti e de falta | 70 |
| 3 | Visualização | ler histogramas, barras e boxplots (quartis, bigodes) e tirar conclusões deles | ajustar a tática na faixa de minutos em que o time mais sofre | 70 |
| 4 | Correlação e relações | calcular e interpretar correlações (Pearson, Spearman), dentro de grupos e entre fontes | montar o plano de treino | 80 |
| 5 | Engenharia de atributos | criar métricas por 90 minutos e de forma recente (`rolling`); codificar, normalizar e discretizar | escalar o time pelo índice de forma | 100 |
| 6 | Regressão linear | interpretar coeficientes; medir MAE, RMSE e R² no teste; comparar com um baseline; prever notas | definir o esquema defensivo contra o próximo adversário | 120 |
| 7 | Regressão logística | ler a matriz de confusão; escolher limiares; precisão, revocação e F1 com classes desbalanceadas; prever lesões | decidir quem poupar pelo risco de lesão | 140 |
| 8 | KNN | entender o efeito da escala na distância; usar validação cruzada; escolher k; comparar com a logística | quem poupar e o substituto mais parecido | 140 |
| 9 | Árvore de decisão | ler as regras e as importâncias de uma árvore; controlar a profundidade e reconhecer sobreajuste | quem poupar, com regras que o técnico entende | 140 |
| 10 | Random Forest | interpretar importâncias; comparar quatro modelos com validação cruzada | escolher o modelo oficial do clube e o foco do treino | 160 |
| 11 | Agrupamento | padronizar e agrupar com K-means; escolher k (silhueta, cotovelo); descrever o perfil dos grupos | escolher a formação contra o estilo do adversário | 140 |
| 12 | PyCaret | comparar o próprio modelo com o AutoML no mesmo problema e prever com ele | poupar jogadores com o modelo vencedor do duelo | 120 |
| Extra | Séries temporais e anomalias | médias móveis e tendência; detectar falhas de sensor (z-score, IQR, sazonalidade semanal); prever a carga | definir a carga de treino da semana | 120 |

Os módulos 7 a 10 e a parte de classificação do 12 usam **o mesmo problema** (risco de lesão), para o aluno
comparar o modelo novo com os anteriores no mesmo tipo de dado.

**Tipos de resposta:** número (com tolerância), categoria, lista, tabela inteira (`DataFrame`, comparada coluna a
coluna) e **previsões**. Nas tarefas de previsão, no estilo Kaggle, o aluno treina com rótulos, prevê um conjunto de
teste sem rótulos e envia as previsões; o servidor mede a métrica com os rótulos ocultos, e o XP depende do
desempenho em relação a um modelo de referência.

**Mensagens de erro pedagógicas:** quando a resposta bate com um erro comum (esquecer duplicatas, usar a média em vez
da mediana, calcular no treino em vez do teste...), o retorno diz qual foi o provável deslize, sem entregar a
resposta.

---

## XP e conversão em nota

- Todos começam com 0 XP. Cada módulo tem um **valor em XP** (tabela acima), que cresce com a dificuldade, não com a
  ordem em que é rodado. A tabela é editável por liga, na aba "XP e notas", e vale para as rodadas abertas depois.
- **70% do valor vêm das tarefas** (divididos entre elas) e **até 30% do relatório** (10% por ponto da rubrica).
  O aquecimento vale 10 XP.
- Vale a **melhor entrega** de cada tarefa; reenviar nunca tira XP. Nas previsões, o XP é proporcional ao
  desempenho: abaixo do modelo ingênuo (baseline), 20%; no nível dele, 40%; no nível do modelo de referência do
  servidor, 100%.
- Um módulo repetido rende XP de novo.
- **No modo carreira**, o XP é sempre inteiro e o semestre soma 100. Nas missões de 7 XP, as tarefas valem 1, 1 e 2
  XP e o relatório vale a própria nota (0 a 3 XP). Na missão 1 (5 XP), cada uma das 4 tarefas vale 1 e o relatório
  vale 1 (nota 2 ou 3); na missão 14 (11 XP), as tarefas valem 2, 3 e 3. O XP parcial das previsões é arredondado.
- **Níveis:** Estagiário de dados (0), Analista júnior (100), Analista (300), Cientista de dados (600) e
  Cientista-chefe (1000 XP).
- **Nota sugerida:** em "XP e notas", defina um **XP de referência** (o XP que equivale a 10). O painel mostra
  `10 × XP ÷ referência`, limitada a 10. É só uma sugestão: deixe vazio para não mostrar.
- **Exportar:** o CSV traz nome, clube, XP total, nota sugerida, XP por rodada e por módulo, relatórios corrigidos e
  pendentes. Abre direto no Excel e no LibreOffice.

O XP não entra na simulação. Em campo, conta só a **decisão** (um modificador limitado da força do time) e a sorte.
Quem não decide joga com a escolha neutra do técnico auxiliar.

---

## Correção dos relatórios

Na aba "Relatórios", os relatórios aparecem por rodada, com os pendentes primeiro. A rubrica:

| Nota | Critério |
|---|---|
| 0 | não responde ao que o técnico precisa |
| 1 | descreve, mas sem se apoiar nos dados |
| 2 | usa os dados, mas a recomendação fica vaga |
| 3 | dados e recomendação claros |

O comentário é opcional e aparece para o aluno junto com a nota. O relatório afeta só o XP, nunca a simulação. O
aluno pode reescrever enquanto a rodada estiver aberta.

---

## Telão

Depois de fechar a rodada, "Transmitir no telão" abre, numa aba nova, a transmissão do fechamento para projetar em
aula: vinheta de abertura, todas as partidas da jornada ao mesmo tempo com relógio e placares ao vivo, narração
dos lances, destaque para cada gol, os números do jogo com mais gols e, no fim, a classificação deslizando para as
novas posições. O botão "Publicar para a turma" aparece no final.

Controles: pausar, acelerar (1x, 2x, 4x), pular para o fim do trecho, recomeçar e tela cheia. Atalhos: espaço,
seta para a direita, `+` e `F`. Os controles somem quando o mouse fica parado. Com a rodada já publicada, o telão
vira reprise.

O telão mostra só clubes, nunca nomes de alunos. Numa liga de 20 clubes, a transmissão de uma jornada leva cerca de
dois minutos em velocidade normal.

---

## Privacidade

- O aluno informa o nome (só o professor vê), o nome do clube e o escudo (a turma vê) e um PIN, guardado só como
  hash. Não pedimos e-mail, CPF, matrícula nem idade de aluno.
- Ficam guardados as respostas enviadas, as decisões, os relatórios (e imagens anexadas), as notas e o XP, para o
  professor acompanhar e avaliar. A finalidade é exclusivamente educacional.
- Os dados ficam no servidor do autor, em São Paulo, até o professor excluir a liga; ligas arquivadas são excluídas
  automaticamente depois de 365 dias.
- Na tela "Meu clube", o aluno baixa uma cópia dos próprios dados. Para corrigir ou apagar, fala com o professor
  (que pode remover o aluno) ou com o autor.
- Estatísticas de uso (Umami, do próprio autor) são anônimas e só são coletadas no navegador depois do aceite.
- Detalhes na [política de privacidade](https://andrebatista.dev.br/liga-da-turma/legal/privacidade.html) e nos
  [termos de uso](https://andrebatista.dev.br/liga-da-turma/legal/termos.html). **Informe a turma** antes de usar.

## Limitações

- As tarefas precisam do Google Colab (ou de um Jupyter com acesso à internet) e de uma conta Google.
- Gráficos e textos não são corrigidos automaticamente.
- A correção automática confere o resultado, não o código: o professor não vê como o aluno chegou à resposta.
- Os dados são sintéticos, gerados por modelos simples, e o futebol simulado não é realista.
- O módulo 12 usa uma versão de testes do PyCaret (4.0.0a8), a única que roda no Python atual do Colab. Uma
  mudança no Colab pode exigir ajuste no notebook.
- Uma conta de professor só é criada pelo autor.
- Por enquanto, só em português.

---

## Licença

Código sob a [licença MIT](LICENSE). Conteúdo (textos, tarefas, dados sintéticos e arte) sob a
[Creative Commons Atribuição-NãoComercial 4.0 (CC BY-NC 4.0)](LICENSE-CONTEUDO.md): você pode usar e adaptar em
aulas e materiais, dando o crédito e sem fins comerciais.

## Como citar

Se usar a Liga da turma em aulas, materiais ou trabalhos, cite o repositório:

**ABNT (NBR 6023):**

BATISTA, André Luiz França. **Liga da turma**: jogo educacional multiplayer para o ensino de Ciência de Dados.
Ituiutaba: Instituto Federal do Triângulo Mineiro, 2026. Software. Disponível em:
https://github.com/andreluizfrancabatista/liga-da-turma. Acesso em: dia mês ano.

**BibTeX:**

```bibtex
@software{batista2026ligadaturma,
  author  = {Batista, André Luiz França},
  title   = {{Liga da turma}: jogo educacional multiplayer para o ensino de Ciência de Dados},
  year    = {2026},
  url     = {https://github.com/andreluizfrancabatista/liga-da-turma},
  license = {MIT (código) e CC BY-NC 4.0 (conteúdo)}
}
```

---

## Créditos

<sub>Desenvolvido por André Luiz França Batista, professor do Instituto Federal do Triângulo Mineiro (IFTM),
campus Ituiutaba. Faz parte de uma série de jogos educacionais com o [SQL Planet](https://andrebatista.dev.br/sql-planet/),
o [Normaliza Aí](https://andrebatista.dev.br/normaliza-ai/) e o
[Faxineiro de Dados](https://andrebatista.dev.br/faxineiro-de-dados/).
Fontes: Barlow e Barlow Condensed (SIL Open Font License). Arte gerada com o Gemini e código escrito com o apoio do
Claude, sob especificação e revisão do autor. Clubes, jogadores, a emissora e os personagens são fictícios.
Componentes de terceiros: [TERCEIROS.md](TERCEIROS.md). Documentação técnica: [README-DEV.md](README-DEV.md).
Arte e prompts: [SPRITES.md](SPRITES.md).</sub>
