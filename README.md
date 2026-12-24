# Liga da turma

Um jogo educacional para a disciplina de Ciência de Dados. Cada aluno é o cientista de dados e o gestor de um clube
de futebol fictício, numa **carreira individual**: o clube disputa o estadual do aluno (um estado brasileiro por
aluno, com clubes controlados pelo jogo) e sobe da Série C à Série A conforme o aluno aprende. O semestre tem
**15 missões**. Em cada uma, o aluno resolve tarefas no **Google Colab** com dados do mercado de jogadores e
escreve um **relatório** ao técnico. A missão entregue paga o clube, faz o campeonato andar e, no fim do semestre,
os aprovados disputam a **Supercopa**.

**Jogar:** https://andrebatista.dev.br/liga-da-turma/

Os alunos entram pelo navegador, com o código da liga, sem cadastro de e-mail. O professor precisa de uma conta:
peça ao autor pelo e-mail andre.iftm@gmail.com.

---

## O que o jogo é, e o que não é

**A Liga da turma é:**

- uma prática de Ciência de Dados com Python (pandas, scikit-learn e, no fim, PyCaret), com tarefas **corrigidas na
  hora**: o aluno envia a resposta pelo Colab e recebe o retorno em segundos, sem a resposta pronta;
- uma nota transparente: o **XP vai de 0 a 100** no semestre e é a própria nota (XP ÷ 10). Aprovação e vaga na
  Supercopa: 60 XP;
- um contexto que dá sentido às análises: limpar a planilha do olheiro, achar jogadores subestimados, prever
  lesões e o potencial de jovens, montar o elenco dentro do orçamento;
- um jogo em que **velocidade não conta**: vale a melhor entrega e errar não tira nada. Depois do prazo, a missão
  ainda vale XP (só paga metade do dinheiro);
- uma ferramenta de acompanhamento: o painel mostra o plano das 15 missões, quem entregou, os relatórios para
  corrigir com uma rubrica de 0 a 3 e a carreira de cada aluno.

**A Liga da turma não é:**

- um curso completo: as missões praticam o que o professor explicou; a teoria fica com a aula;
- um ambiente de programação: o código do aluno roda no Colab, e o jogo nunca executa código enviado;
- um avaliador de gráficos ou de texto: gráficos vão anexados ao relatório e quem corrige é o professor;
- uma simulação de futebol realista: o campeonato é um pano de fundo. A posição na tabela vem do XP; o elenco e o
  dinheiro decidem como os jogos acontecem (placares, gols, artilharia), nunca a nota.

---

## Para quem e quanto tempo

- **Público:** graduação em Ciência da Computação e áreas afins, em disciplinas de Ciência de Dados, Aprendizado de
  Máquina ou Inteligência Artificial.
- **Pré-requisito:** Python básico (variáveis, listas, funções, laços). A primeira missão começa no `pandas`; os
  notebooks trazem um quadro com os comandos de cada missão.
- **Ritmo:** uma missão por semana, numa aula de 60 minutos depois da parte expositiva. O professor libera as
  missões no ritmo da turma.
- **Equipamento:** computador com navegador e uma conta Google para o Colab. A tela do clube funciona no celular;
  as tarefas, só no computador.
- **Tamanho da turma:** até 27 alunos por liga (um estado para cada um).
- **Idioma:** português.

---

## Como é uma missão

| Momento | O que acontece | Onde |
|---|---|---|
| Início da aula | O professor libera a próxima missão (aba Missões do painel) | painel |
| 0 a 40 min | **Tarefas:** três tarefas (t1, t2, t3) com uma amostra própria do mercado de jogadores | Colab |
| 40 a 60 min | **Relatório ao técnico:** texto curto, com gráfico anexado se quiser | site, aba Missões |
| Até a aula seguinte | Quem não terminou continua em casa. O professor encerra o prazo quando quiser | Colab e site |
| Depois da correção | Quando o professor corrige o relatório, o estadual do aluno joga 2 ou 3 rodadas | site, aba Carreira |
| A qualquer hora | Gestão do clube: contratar e vender, melhorar departamentos, pedir empréstimo | site, abas Gestão e Mercado |

O site do aluno acompanha os envios do Colab em tempo quase real, e as abas Carreira, Missões e Gestão ganham uma
marca quando há novidade (rodadas jogadas, missão liberada, resposta do banco).

---

## Passo a passo do aluno

1. **Entrar na liga:** em https://andrebatista.dev.br/liga-da-turma/, clique em "Entrar numa liga", informe o código
   que o professor passou, escolha o nome do clube, informe o próprio nome (só o professor vê) e crie um PIN de 6
   números. Para voltar depois: código da liga, nome do clube e PIN.
2. **Escolher o estado:** na aba Carreira, entre os estados ainda livres. O jogo cria o estadual, o elenco inicial
   (18 jogadores modestos) e o caixa inicial.
3. **Montar o clube:** em "Meu clube", escolha as cores e monte o escudo (forma, padrão, símbolo e tamanho).
4. **Copiar o token:** na aba Missões, "Mostrar token". É a chave do Colab: não deve ser compartilhada. Se vazar, o
   aluno gera outro na hora.
5. **Abrir no Colab:** na missão liberada, o botão "Abrir no Colab" leva ao notebook. A primeira célula instala a
   biblioteca `liga` e pede o token.
6. **Resolver e enviar:** `liga.tarefas()` lista as tarefas, `liga.dados("tabela")` traz os dados,
   `liga.enunciado("t1")` mostra o enunciado e `liga.enviar("t1", resposta)` corrige na hora. `liga.dica("t1")`
   mostra uma dica por vez.
7. **Relatar:** escreva ao técnico o que descobriu e o que recomenda, em poucas linhas e sem jargão. Um gráfico pode
   ir anexado (PNG ou JPG, até 5 MB).
8. **Gerir:** com o dinheiro das missões, contrate no Mercado, melhore os departamentos e o estádio na Gestão e
   mande relatórios de scouting pelo Colab (`liga.scouting(...)`) para liberar contratações caras.

---

## A carreira

- **Estadual:** o clube do aluno e 21 clubes do jogo, 7 em cada divisão. O semestre tem 3 fases (5 missões cada).
  Cada fase é um campeonato de 8 clubes em turno e returno; os 4 primeiros sobem de divisão.
- **Posição pelo XP:** a posição na tabela segue o aproveitamento do XP já disputado: 90% ou mais, 1º lugar; 80%,
  2º; 70%, 3º; 60%, 4º; e assim por diante. O elenco decide os placares e quem marca, não a posição.
- **Uma missão, uma rodada:** cada missão completa (todas as tarefas enviadas e o relatório corrigido, ou o prazo
  encerrado sem relatório) joga 2 ou 3 rodadas no calendário do aluno. Sem entrega, o estadual não anda.
- **Dinheiro:** cada missão entregue paga R$ 600 mil, mais até R$ 400 mil pela qualidade (proporcional ao XP da
  missão). Depois do prazo, paga metade. Cada missão jogada rende bilheteria e cobra os salários. Os clubes do jogo acompanham a força do seu time, para os placares continuarem plausíveis. Dinheiro nunca vira XP.
- **Gestão:** seis departamentos de nível 1 a 5 (centro de treinamento, departamento médico, análise de desempenho,
  scouting, academia de base e estádio). O elenco tem de 16 a 30 jogadores, com pelo menos 2 goleiros; vender paga
  metade do valor.
- **Mercado:** uma base de 2000 jogadores fictícios, a mesma para a turma. Acima de R$ 500 mil, só com um relatório
  de scouting que analise o jogador.
- **Banco:** o aluno pede um empréstimo com uma justificativa, e o professor aprova (com o valor pedido ou outro) ou
  recusa.
- **Festa da torcida:** a missão 15 acontece no próprio jogo, sem XP: o aluno escolhe a cor do uniforme
  comemorativo e o lema da torcida.
- **Homologação e Supercopa:** no fim do semestre, o professor homologa. Os relatórios sem correção contam zero, as
  rodadas finais são jogadas e a nota fica definitiva. Os aprovados (60 XP ou mais) disputam a Supercopa, um
  mata-mata sorteado em que a chance de vitória cresce com o XP. O professor pode projetar o sorteio no telão.

---

## Criar e gerenciar ligas

Uma **liga** é uma turma num semestre. Um professor pode ter várias ao mesmo tempo, cada uma com o seu código.

- **Criar:** no painel, "Nova liga", com o nome (por exemplo, "Ciência de Dados 2027/1 - Turma A"). Passe o código
  para a turma. Enquanto a liga está "em preparação", os alunos entram, escolhem o estado e cuidam do clube.
- **Iniciar:** "Iniciar liga". A partir daí, o professor libera as missões, uma por vez, na ordem.
- **Missões:** a aba Missões mostra o plano das 15 missões (fase, situação, entregas e relatórios a corrigir),
  libera a próxima e encerra o prazo de cada uma.
- **Carreiras:** pedidos ao banco, a carreira de cada aluno (caixa, divisão, posição, elenco), ajustes (desfazer o
  último nível de um departamento) e a Supercopa.
- **Alunos:** nome, clube, entrada e último acesso; o professor pode corrigir o nome, renomear o clube, gerar um PIN
  novo para quem esqueceu e remover um aluno (os dados dele são apagados).
- **Código:** "Trocar código" invalida o anterior, também para o login de quem já entrou.
- **Novo semestre:** "Duplicar para outro semestre" cria uma liga com as mesmas configurações, sem alunos.
- **Resetar progresso:** volta a liga para "em preparação" e apaga missões, entregas, XP e os estaduais. Dá para
  manter os alunos, os clubes e os PINs (útil depois de um teste com a turma).
- **Encerrar:** ninguém mais entra e as missões não recebem entregas; os alunos ainda consultam a carreira e o XP.
  Exporte o CSV com as notas.
- **Arquivar:** tira a liga da lista principal e corta o acesso dos alunos. Ligas arquivadas são **excluídas
  automaticamente depois de 365 dias**; a data aparece na lista.
- **Excluir:** apaga tudo na hora. O jogo pede o nome da liga e oferece o CSV antes.

---

## As missões e o que cada uma avalia

| # | Missão | O que pratica | XP |
|---|---|---|---|
| 1 | Abertura: o mercado | conhecer o jogo e o mercado com pandas (filtrar, contar, média por grupo, ordenar) e enviar o primeiro relatório de scouting | 5 |
| 2 | A planilha do olheiro (Limpeza I) | linhas repetidas, valores ausentes, textos com espaços e maiúsculas | 7 |
| 3 | Números que vieram como texto (Limpeza II) | números como texto (R$, mil, mi, vírgula), unidades e junção de tabelas | 7 |
| 4 | Gráficos do mercado (Visualização) | barras com groupby, histograma com faixas dadas e dispersão | 7 |
| 5 | O que acompanha a reputação (Correlação) | Pearson entre pares de colunas, corrwith, valor absoluto e Spearman | 7 |
| 6 | Indicadores do olheiro (Criação de atributos) | soma por jogador, indicadores por 90 minutos, preço por gol e mínimo de minutos | 7 |
| 7 | A reputação que os números justificam (Regressão linear) | coeficiente, intercepto, R², previsão e resíduos | 7 |
| 8 | Quem vai se lesionar (Regressão logística) | acurácia, matriz de confusão, recall, limiar e previsão de lesões | 7 |
| 9 | O substituto mais parecido (KNN) | padronização, vizinhos mais próximos, classificação da posição e escolha do k | 7 |
| 10 | Bons negócios (Árvore de decisão) | raiz e corte, importância dos atributos, profundidade e sobreajuste | 7 |
| 11 | Até onde ele vai chegar (Random forest) | R² e erro médio na validação, importâncias e previsão do potencial | 7 |
| 12 | Perfis de jogador (Agrupamento) | padronização, inércia, perfis de grupo e o perfil que falta no elenco | 7 |
| 13 | Comparar modelos (PyCaret) | validação cruzada à mão, PyCaret (compare_models) e previsão do rendimento | 7 |
| 14 | A janela final | combinações no orçamento (itertools), custo-benefício e decisão com análise | 11 |
| 15 | Festa da torcida | entretenimento, no próprio jogo | 0 |

Cada missão de conteúdo tem três tarefas (a missão 1 tem quatro) com 4 variações cada, e cada aluno recebe uma
amostra própria do mercado.

**Tipos de resposta:** número (com tolerância), categoria, lista, tabela inteira (`DataFrame`, comparada coluna a
coluna) e **previsões**. Nas tarefas de previsão, no estilo Kaggle, o aluno treina com rótulos, prevê um conjunto de
teste sem rótulos e envia as previsões; o servidor mede a métrica com os rótulos ocultos, e o XP depende do
desempenho em relação a um modelo de referência.

**Mensagens de erro pedagógicas:** quando a resposta bate com um erro comum (esquecer duplicatas, usar a média em vez
da mediana, calcular no treino em vez do teste...), o retorno diz qual foi o provável deslize, sem entregar a
resposta.

---

## XP e nota

- O XP é sempre inteiro e o semestre soma **100**. A nota é o XP dividido por 10.
- Nas missões de 7 XP, as tarefas valem 1, 1 e 2 XP e o relatório vale a própria nota da rubrica (0 a 3 XP). Na
  missão 1 (5 XP), cada uma das 4 tarefas vale 1 e o relatório vale 1 (nota 2 ou 3); na missão 14 (11 XP), as
  tarefas valem 2, 3 e 3.
- Vale a **melhor entrega** de cada tarefa; reenviar nunca tira XP. Nas previsões, o XP é proporcional ao
  desempenho e arredondado.
- **Níveis:** Estagiário de dados (0), Analista júnior (20), Analista (40), Cientista de dados (60, a aprovação) e
  Cientista-chefe (90 XP).
- **Exportar:** o CSV traz nome, clube, XP total, nota, nível, relatórios corrigidos e pendentes e o XP de cada
  missão. Abre direto no Excel e no LibreOffice.

---

## Correção dos relatórios

Na aba "Relatórios", os relatórios aparecem por missão, com os pendentes primeiro. A rubrica:

| Nota | Critério |
|---|---|
| 0 | não responde ao que o técnico precisa |
| 1 | descreve, mas sem se apoiar nos dados |
| 2 | usa os dados, mas a recomendação fica vaga |
| 3 | dados e recomendação claros |

O comentário é opcional e aparece para o aluno junto com a nota. O aluno pode reescrever enquanto o prazo estiver
aberto, e o relatório volta para a fila. As rodadas da missão só acontecem depois da correção.

---

## Privacidade

- O aluno informa o nome (só o professor vê), o nome do clube e o escudo (a turma vê) e um PIN, guardado só como
  hash. Não pedimos e-mail, CPF, matrícula nem idade de aluno.
- Ficam guardados as respostas enviadas, os relatórios (e imagens anexadas), as notas, o XP e a carreira do clube,
  para o professor acompanhar e avaliar. A finalidade é exclusivamente educacional.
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
