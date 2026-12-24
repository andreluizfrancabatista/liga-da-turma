# Liga da turma - núcleo do modo carreira

Dec 22, 2026 · @André

## Visão e princípios

Cada aluno administra um clube de futebol numa carreira individual, na qual a aprendizagem de Ciência de Dados é o principal mecanismo de desenvolvimento econômico, tecnológico e esportivo do clube.

| Pilar | Como aparece no jogo |
| --- | --- |
| Progressão individual | Cada aluno joga sozinho no seu universo e não disputa pontos com os colegas |
| Economia | Toda missão entregue gera dinheiro, em valores previsíveis |
| Gestão orientada por dados | Nenhuma contratação importante acontece sem análise de dados |
| Comunidade | A Supercopa reúne os aprovados no fim do semestre |

Regras firmes:

- A nota vem só do XP (0 a 100). O dinheiro nunca vira nota, e o XP nunca compra nada.
- O XP decide a posição do clube na tabela. O elenco decide como os jogos acontecem (placares, recordes, prêmios), nunca a posição.
- Sem entrega, sem jogos: o campeonato de cada aluno anda no ritmo das entregas dele.
- Aprovação na disciplina e vaga na Supercopa: 60 XP ou mais.
- O servidor nunca executa código do aluno. Todo código roda no Colab.
- Tudo é fictício: clubes, jogadores, cidades e competições.
- Nos textos do jogo não se usa travessão; usa-se hífen.

## Dois sistemas independentes: XP e R$

A mesma entrega alimenta os dois sistemas, mas cada um tem o seu livro-caixa e nenhum converte no outro.

|  | XP | R$ (reais fictícios) |
| --- | --- | --- |
| Origem | Tarefas corrigidas automaticamente e relatórios corrigidos pelo professor | Missões entregues, bilheteria e bônus de constância do scouting |
| Escala | 0 a 100 no semestre; 100 = tudo entregue e correto | Sem teto |
| Decide | Nota, posição na tabela, acessos, título e Supercopa | Elenco, departamentos e estádio: placares, recordes, prêmios e público |
| Não depende de | Resultado em campo, mercado, dinheiro | Nota (gastar bem ou mal não muda o XP) |

Mudança em relação ao código atual: hoje o XP é absoluto e a nota sugerida é 10 × XP ÷ referência. No modo carreira, o XP passa a ser a própria nota, de 0 a 100. Atualização (dez/2026): o XP é sempre inteiro. O relatório vale a nota (0 a 3 XP; na missão 1, até 1 XP) e as tarefas ficam com o resto (nas missões de 7 XP, 1, 1 e 2).

## Universo do aluno

Cada aluno tem um universo próprio: o clube dele e 21 clubes controlados pelo jogo (7 por divisão), com nomes e cidades fictícios inspirados no estado escolhido. O estado é identidade do universo, não geografia fiel. Cada estado tem um único dono, e a turma tem até 27 alunos. O tamanho da turma (10, 25 ou 27 alunos) não muda os campeonatos, porque cada universo é completo, com os seus 21 clubes do jogo.

O clube começa pequeno:

| Item | Início |
| --- | --- |
| Caixa | R$ 300 mil |
| Elenco | 18 jogadores, nota média 45 |
| Folha salarial | cerca de R$ 18 mil por rodada |
| Estádio | nível 1, bilheteria de R$ 50 mil por rodada |
| Centro de treinamento, departamento médico, academia de base | nível 1 |
| Análise e scouting | nível 1 (quase nada) |
| Divisão | Série C |

No primeiro acesso, o aluno escolhe o estado (entre os ainda livres), o nome do clube e o escudo (o editor atual, com o seletor de cores, é aproveitado).

## Calendário: uma entrega, uma rodada

Cada estadual tem calendário próprio: a rodada acontece quando o aluno entrega a missão. Se o aluno de MG entrega na segunda, a rodada do Mineiro é na segunda; se o aluno da BA não entrega, a rodada do Baiano não acontece. O professor libera as missões no ritmo da turma, e o aluno não passa à frente do que foi liberado.

| Fase | Missões | Jogos por rodada | Ao fim da fase |
| --- | --- | --- | --- |
| Série C | 1 a 5 | 2, 3, 3, 3, 3 | Sobem os 4 primeiros |
| Série B | 6 a 10 | 2, 3, 3, 3, 3 | Sobem os 4 primeiros |
| Série A | 11 a 15 | 2, 3, 3, 3, 3 | 1º é campeão estadual |

- Cada divisão tem 8 clubes em turno e returno: 14 jogos por fase. A última rodada tem 3 jogos para deixar espaço ao ajuste final da tabela (ver Como os jogos são gerados).
- Entregar é enviar todas as tarefas da missão, certas ou erradas. Reenviar melhora o XP e a posição nas rodadas seguintes, mas não gera rodada nova.
- A última rodada de cada fase espera o professor corrigir os relatórios daquela fase. A última rodada da Série A espera a homologação.
- Quem entrega atrasado joga as rodadas atrasadas na hora: 10 missões entregues de uma vez são 10 rodadas, e o clube pode subir da C para a B e da B para a A no mesmo dia.
- Quem não sobe repete a divisão numa fase nova, com as missões seguintes.
- Na homologação, o campeonato que não terminou fica como está: o clube termina na divisão e na posição em que parou.
- A escalação é automática (os melhores por posição), mas o aluno pode alterar antes da próxima entrega.

## Como os jogos são gerados

Cada rodada sorteia placares plausíveis até encontrar um conjunto em que o clube do aluno fica na posição definida pelo XP (ver Posição na tabela). A força dos elencos decide o resto: por quanto se ganha, quem marca, quem é o artilheiro.

Os gols esperados de cada jogo vêm da diferença de força, com teto para os placares continuarem plausíveis:

```latex
v = T \cdot \tanh\left(\frac{K (F_A - F_B)}{T}\right) + m \qquad g_A \sim \mathrm{Poisson}(1{,}3\, e^{v}) \qquad g_B \sim \mathrm{Poisson}(1{,}3\, e^{-v})
```

Parâmetros: K = 0,09; teto T = 1,2; mando m = 0,1 a favor do mandante.

- O sorteio prefere tabelas equilibradas: antes da última rodada da fase, a diferença de pontos entre os clubes fica pequena, para que qualquer posição final ainda seja alcançável.
- Com elenco forte, o aluno chega à posição com mais pontos, saldo e gols. Com elenco fraco, chega no limite, com placares apertados.
- O motor de lances do telão atual é aproveitado: os atributos decidem quem participa de cada lance.
- O resultado é fixado no sorteio (semente gravada): assistir de novo mostra o mesmo jogo.

## Economia

O dinheiro é previsível: o aluno sabe antes quanto cada entrega rende. Com tudo entregue e correto, o clube recebe cerca de R$ 1,1 milhão por missão.

Receitas por missão entregue:

| Fonte | Valor | Regra |
| --- | --- | --- |
| Entrega da missão | até R$ 600 mil | proporcional às tarefas entregues |
| Qualidade da missão | até R$ 400 mil | proporcional ao acerto (tarefas e relatório) |
| Bilheteria | R$ 50 mil (nível 1) a R$ 230 mil (nível 5) | sobe com o estádio |
| Constância do scouting | R$ 100 mil | relatório de scouting enviado com a missão |
| Missões adicionais | definidas pelo professor | valores fixos e anunciados |

Custos e preços:

| Nota do jogador | Valor de mercado | Salário por rodada |
| --- | --- | --- |
| 45 | R$ 101 mil | R$ 1 mil |
| 50 | R$ 170 mil | R$ 1,7 mil |
| 55 | R$ 287 mil | R$ 2,9 mil |
| 60 | R$ 484 mil | R$ 4,8 mil |
| 65 | R$ 815 mil | R$ 8,2 mil |
| 70 | R$ 1,37 milhão | R$ 13,7 mil |
| 75 | R$ 2,31 milhões | R$ 23,1 mil |
| 80 | R$ 3,90 milhões | R$ 39 mil |

- Valor de mercado: R$ 60 mil × 1,11^(nota − 40). Cada 6,6 pontos de nota dobram o preço.
- Salário por rodada: 1% do valor de mercado.
- Venda: o clube recebe 50% do valor de mercado. Entrega atrasada paga 50% do valor da missão (o XP conta normalmente).
- A nota do jogador é a verdadeira, que o aluno não vê. O preço segue a reputação, que erra (ver Mercado). É aí que a análise de dados dá lucro.

## Mercado e base de jogadores

A turma compartilha uma base de 2.000 jogadores fictícios; cada universo tem as suas próprias instâncias e transações. O mesmo jogador pode ser contratado pelos 25 alunos, cada um no seu universo.

Cada jogador tem três camadas de dados:

| Camada | Conteúdo | Quem vê |
| --- | --- | --- |
| Verdadeira | Atributos reais (finalização, passe, marcação, velocidade, resistência, goleiro) e potencial | Só o simulador |
| Observada | Idade, posição, altura, peso, pé, histórico de temporadas (jogos, minutos, gols, assistências, passes certos, desarmes, lesões), gerado dos atributos com ruído | O aluno, pela biblioteca `liga` no Colab |
| Reputação | Uma nota pública que exagera gols e juventude e ignora minutos jogados | Todos; é ela que define o preço e o salário |

- Como o preço segue a reputação, há jogadores caros e fracos (artilheiros de poucos minutos) e baratos e bons (volantes regulares). Quem analisa os dados encontra os subvalorizados.
- Regra: contratações acima de R$ 500 mil exigem um relatório de análise enviado pelo Colab (candidatos comparados, indicadores usados, escolha justificada). Sem relatório, o botão de contratar fica bloqueado.
- O servidor não corrige a análise para a nota. O mercado premia sozinho: quem escolhe bem recebe um jogador melhor do que pagou. Um elenco melhor não muda a posição, mas aparece nos placares, nos recordes e nos prêmios.
- Os elencos dos clubes controlados pelo jogo não estão à venda; o mercado é a base de 2.000.

## Departamentos

Todos começam no nível 1 e vão até o 5. Subir custa R$ 300 mil (para o 2), R$ 800 mil (3), R$ 1,5 milhão (4) e R$ 2,5 milhões (5). Os efeitos abaixo são o ponto de partida e serão calibrados na implementação, com a mesma simulação do semestre.

| Departamento | Efeito por nível |
| --- | --- |
| Centro de treinamento | Evolução por rodada dos jogadores rumo ao potencial: +0,1 a +0,5 ponto; jovens evoluem mais |
| Departamento médico | Menos lesões e recuperação mais rápida |
| Análise de desempenho | Relatório do próximo adversário e ajuste tático de +0,5 a +2 na força |
| Scouting | Libera mais dados da base e reduz o ruído (ver Scouting) |
| Academia de base | A cada fase, de 1 a 3 jovens com potencial alto e salário baixo |
| Estádio | Bilheteria de R$ 50 mil, 80 mil, 120 mil, 170 mil e 230 mil por rodada |

## Scouting e automação no Colab

A automação roda no Colab, nunca no servidor. O aluno mantém um notebook de scouting que, a cada missão, consulta a base, filtra, calcula indicadores, encontra oportunidades e envia o relatório ao jogo pela biblioteca `liga`. O jogo mostra o relatório e aplica os bônus.

| Nível | Nome | O que a base libera | O que o relatório pode fazer |
| --- | --- | --- | --- |
| 1 | Consultas manuais | Idade, posição, última temporada, ruído alto | Listar candidatos |
| 2 | Filtros e indicadores | Histórico de 3 temporadas | Indicadores por 90 minutos e ranking |
| 3 | Relatórios automatizados | Dados de lesões e minutos por jogo | Relatório completo a cada missão, com gráficos |
| 4 | Modelos preditivos | Ruído menor nas estatísticas | Previsão de desempenho e de valor justo |
| 5 | Scouting automatizado | Todas as colunas, ruído mínimo | Lista de alvos com preço justo e risco |

O primeiro relatório de scouting vale XP, como tarefa da missão 1. Do segundo em diante, o scouting rende só dinheiro e vantagens no clube. Bônus de constância, a cada missão entregue com relatório de scouting:

- R$ 100 mil no caixa.
- Uma sequência de missões seguidas reduz o ruído da base em um degrau extra (até o limite do nível seguinte).
- Uma missão sem relatório zera a sequência, mas não tira o nível já comprado.

## Posição na tabela: o XP decide

A posição do clube é definida pelo aproveitamento: XP obtido ÷ XP máximo das missões já entregues, desde o início do semestre. No fim da Série A, com todas as missões entregues, o aproveitamento é a própria nota.

| Aproveitamento | Posição | Nas Séries C e B | Na Série A |
| --- | --- | --- | --- |
| 90% a 100% | 1º | Sobe | Campeão estadual |
| 80% a 89% | 2º | Sobe | Vice |
| 70% a 79% | 3º | Sobe | 3º lugar |
| 60% a 69% | 4º | Sobe | 4º lugar |
| 50% a 59% | 5º | Não sobe | 5º lugar |
| 40% a 49% | 6º | Não sobe | 6º lugar |
| 30% a 39% | 7º | Não sobe | 7º lugar |
| menos de 30% | 8º | Não sobe | 8º lugar |

- Rodada a rodada, a tabela acompanha o aproveitamento: entregou bem, sobe; entregou mal, cai. A posição fica exata na última rodada da fase.
- O XP é a soma das tarefas automáticas com os relatórios já corrigidos; relatório pendente conta zero. Por isso a última rodada de cada fase espera a correção.
- Aprovação e vaga na Supercopa: nota final a partir de 60, em qualquer divisão em que o clube esteja.
- Dinheiro, elenco e departamentos nunca mudam a posição.

## Supercopa

A Supercopa reúne os clubes licenciados num mata-mata de jogo único, num universo temporário compartilhado, na aula de encerramento. O título é honorífico e não vale nota.

- Na homologação, cada clube é congelado (elenco, atributos, instalações). O retrato aparece no telão: são os jogadores do aluno que fazem os lances.
- Chaveamento pelo XP final; se o número de clubes não for potência de 2, os de maior XP avançam direto na primeira fase.
- A chance de vitória vem só do XP, com expoente k = 2:

```latex
P(A) = \frac{XP_A^{\,k}}{XP_A^{\,k} + XP_B^{\,k}}
```

| Confronto (XP) | k = 1 | k = 2 | k = 3 |
| --- | --- | --- | --- |
| 100 x 90 | 52,6% | 55,2% | 57,8% |
| 100 x 80 | 55,6% | 61,0% | 66,1% |
| 90 x 70 | 56,2% | 62,3% | 68,0% |
| 80 x 60 | 57,1% | 64,0% | 70,3% |
| 100 x 60 | 62,5% | 73,5% | 82,2% |

- O vencedor é sorteado com essa probabilidade; depois o placar é gerado coerente com o resultado. Cerca de 1 jogo em 4 termina empatado e vai para os pênaltis, com o vencedor já sorteado.
- O k fica configurável pelo professor (1 a 3). Tamanho da turma: com 2, 4, 8 ou 16 aprovados, o chaveamento é completo; com outro número, os de maior XP avançam direto na primeira fase. Com um aprovado só, ele é o campeão; sem aprovados, não há Supercopa.

## Teste da geração de resultados

Num teste com 200 fases por cenário, a geração levou o clube do aluno à posição exata no fim da fase em 98% a 100% dos casos, com placares plausíveis. O cenário mais difícil é o salto de última hora do 8º para o 1º (aluno que reenvia e melhora várias missões antes da última entrega da fase).

| Cenário (posição-alvo nas 5 rodadas) | Posição final exata | Maior diferença de pontos na tabela |
| --- | --- | --- |
| Estável em 2º | 100% | 10,5 |
| Melhora aos poucos (6º para 2º) | 100% | 14,1 |
| Piora no fim (1º para 4º) | 100% | 11,0 |
| Salto no fim: 1º para 5º | 100% | 9,2 |
| Salto no fim: 3º para 1º | 100% | 10,8 |
| Salto no fim: 8º para 1º | 98,0% | 6,5 |
| Alvos aleatórios | 98,5% | 10,1 |

- Com a última rodada de 3 jogos e a preferência por tabelas equilibradas, o sorteio simples já resolve quase todos os casos.
- Para os casos restantes, a implementação monta a última rodada por busca dirigida (escolhe os resultados diretamente), e os testes automáticos cobrem todos os saltos de posição possíveis.
- A economia (preços, receitas, departamentos) não decide mais a posição. Ela será calibrada para que o elenco faça diferença visível em placares e recordes.
- O script do teste será versionado no repositório.

## Missões

São 15 missões, 5 por fase. As 14 primeiras somam os 100 XP do semestre (o valor de cada uma é configurável). A 15ª é de entretenimento: não tem conteúdo da disciplina, não vale XP e dispara a última rodada da Série A, que espera a homologação.

| Missão | Fase | Módulo | Missão no clube | Peça do scouting |
| --- | --- | --- | --- | --- |
| 1 | C | Abertura | Escolher estado, nome, escudo; primeira consulta à base | Consulta manual (vale XP) |
| 2 | C | Limpeza 1 | Limpar a planilha suja dos olheiros | Carregar e limpar a base |
| 3 | C | Limpeza 2 | Unir histórico de temporadas e tratar faltantes | Base pronta para análise |
| 4 | C | Visualização | Comparar candidatos a uma posição com gráficos | Gráficos no relatório |
| 5 | C | Correlação | Quais estatísticas acompanham o desempenho | Escolha de indicadores |
| 6 | B | Atributos | Criar indicadores por 90 minutos | Ranking por indicadores |
| 7 | B | Regressão linear | Prever o valor justo e achar subvalorizados | Preço justo |
| 8 | B | Regressão logística | Prever risco de lesão | Risco por jogador |
| 9 | B | KNN | Achar substitutos parecidos com um titular | Busca por semelhança |
| 10 | B | Árvore de decisão | Regras de contratação explicáveis | Regras no relatório |
| 11 | A | Random forest | Prever evolução e potencial | Previsão de potencial |
| 12 | A | Agrupamento | Perfis de jogadores e de adversários | Perfis |
| 13 | A | PyCaret | Comparar modelos e automatizar | Pipeline completo |
| 14 | A | Extra | Missão aberta de análise do clube | Relatório final |
| 15 | A | Festa da torcida | Entretenimento: uniforme comemorativo, hino e foto oficial do elenco | - |

As missões 1 a 14 seguem o formato atual: tarefas com 4 variações e correção automática, mais o relatório do módulo.

## O que se aproveita e o que muda no código

Cerca de metade do sistema atual é aproveitada sem mudança; a mudança se concentra no campeonato, na economia e nos dados dos módulos.

| Parte | Situação |
| --- | --- |
| Contas, tokens, turmas, privacidade, retenção, Umami | Aproveitado |
| Correção automática, relatórios, biblioteca `liga` | Aproveitado; a `liga` ganha funções de mercado e scouting |
| Editor de escudo e arte | Aproveitado; faltam cenários de estádio por nível |
| Telão e motor de lances | Aproveitado; a força passa a vir do elenco |
| XP | Ajustado: escala de 0 a 100 |
| Liga compartilhada, rodadas, decisões | Substituído por universos individuais, com rodadas disparadas pela entrega |
| Geradores dos módulos 1 a 12 e extra | Reescritos com dados do mercado |
| Base de 2.000 jogadores, mercado, caixa, departamentos, licença, Supercopa | Novo |

Ordem sugerida para a implementação, com aprovação a cada etapa: 1) base de jogadores e gerador de rodadas com posição-alvo; 2) universo, calendário por entrega e tabela pelo XP; 3) economia, mercado e departamentos; 4) scouting no Colab; 5) missões dos módulos; 6) homologação e Supercopa.

## Decisões

Tomadas em 22 e 23/12/2026:

- Cada estado tem um único dono; a turma tem até 27 alunos, e o tamanho não muda os campeonatos.
- O XP decide a posição pelas faixas de aproveitamento; sobem 4 por divisão; aprovação e Supercopa com 60 XP.
- Sem entrega, sem jogos: cada estadual tem calendário próprio, e entregar é enviar todas as tarefas da missão.
- A última rodada de cada fase espera a correção dos relatórios; a da Série A espera a homologação.
- 15 missões, 5 por fase; a 15ª é de entretenimento e não vale XP.
- O primeiro relatório de scouting vale XP; os seguintes, só dinheiro e vantagens.
- Entrega atrasada paga 50% do dinheiro; o XP conta normalmente.
- O elenco e o dinheiro decidem placares, recordes e prêmios, nunca a posição.
- Supercopa: chance pelo XP com k = 2.

Em aberto: nenhuma decisão pendente neste núcleo.
