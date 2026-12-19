/**
 * Roteiro da transmissão do telão. Funções puras (sem React), testadas em tests/roteiro.test.js.
 *
 * A transmissão é uma sequência de blocos: abertura (vinheta), uma jornada de cada vez (relógio de 0 a 90,
 * com os lances na ordem) e, no fim, a tabela. Dentro de uma jornada, o relógio para um pouco em cada gol.
 */

export const MINUTOS = 90;
// Segundos de relógio real por minuto de jogo, na velocidade 1x
export const SEGUNDOS_POR_MINUTO = 0.45;
// Pausas, em segundos na velocidade 1x
export const PAUSA = { abertura: 4.5, gol: 2.4, intervalo: 1.5, fim_jornada: 6, tabela: 0 };
export const VELOCIDADES = [1, 2, 4];
// Quantas variantes de cada fala do narrador existem em pt-BR.json (telao.narracao.<tipo>_<n>)
export const FALAS = { gol: 4, gol_penalti: 2, gol_assistencia: 3, trave: 3, defesa: 3, cartao_vermelho: 2, lesao: 2 };

export function montarRoteiro(telao) {
  const blocos = [{ tipo: 'abertura', duracao: PAUSA.abertura }];
  for (const jornada of telao.jornadas) {
    const lances = [];
    jornada.partidas.forEach((partida, indice) => {
      for (const lance of partida.lances) lances.push({ ...lance, partida: indice });
    });
    // Ordem estável: minuto e depois a ordem das partidas na grade
    lances.sort((a, b) => a.minuto - b.minuto || a.partida - b.partida);
    blocos.push({ tipo: 'jornada', numero: jornada.numero, partidas: jornada.partidas, lances });
    blocos.push({ tipo: 'fim_jornada', numero: jornada.numero, partidas: jornada.partidas, duracao: PAUSA.fim_jornada });
  }
  blocos.push({ tipo: 'tabela' });
  return blocos;
}

/** Placar de cada partida considerando só os `indice` primeiros lances da jornada. */
export function placares(bloco, indice) {
  const gols = bloco.partidas.map(() => [0, 0]);
  for (const lance of bloco.lances.slice(0, indice)) {
    if (lance.tipo === 'gol') gols[lance.partida][lance.lado === 'mandante' ? 0 : 1] += 1;
  }
  return gols;
}

function entrar(bloco) {
  const pausa = bloco && bloco.tipo !== 'jornada' && bloco.tipo !== 'tabela' ? bloco.duracao : 0;
  return { minuto: 0, indice: 0, espera: pausa, destaque: null };
}

export function inicio(roteiro) {
  return { bloco: 0, ...entrar(roteiro[0]), ultimo: null };
}

/**
 * Avança a transmissão em `segundos` de relógio real e devolve o novo estado:
 * { bloco, minuto, indice (lances já mostrados), espera (pausa em curso), destaque (gol ou intervalo), ultimo }.
 */
export function avancar(roteiro, estado, segundos) {
  let { bloco, minuto, indice, espera, destaque, ultimo } = estado;
  let resta = segundos;
  while (resta > 1e-9 && bloco < roteiro.length) {
    const atual = roteiro[bloco];
    if (atual.tipo === 'tabela') break;
    if (espera > 0) {
      const usado = Math.min(espera, resta);
      espera -= usado;
      resta -= usado;
      if (espera > 1e-9) break;
      espera = 0;
      destaque = null;
      if (atual.tipo !== 'jornada') {
        bloco += 1;
        ({ minuto, indice, espera, destaque } = entrar(roteiro[bloco]));
      }
      continue;
    }
    const alvo = Math.min(MINUTOS, minuto + resta / SEGUNDOS_POR_MINUTO);
    let gol = null;
    for (let k = indice; k < atual.lances.length && atual.lances[k].minuto <= alvo; k += 1) {
      if (atual.lances[k].tipo === 'gol') {
        gol = k;
        break;
      }
    }
    const parada = gol === null ? alvo : atual.lances[gol].minuto;
    const intervalo = minuto < 45 && parada > 45;
    const ate = intervalo ? 45 : parada;
    resta -= (ate - minuto) * SEGUNDOS_POR_MINUTO;
    minuto = ate;
    if (intervalo) {
      while (indice < atual.lances.length && atual.lances[indice].minuto <= 45) indice += 1;
      espera = PAUSA.intervalo;
      destaque = { tipo: 'intervalo' };
    } else if (gol !== null) {
      indice = gol + 1;
      espera = PAUSA.gol;
      destaque = atual.lances[gol];
    } else {
      while (indice < atual.lances.length && atual.lances[indice].minuto <= minuto) indice += 1;
      if (minuto >= MINUTOS) {
        bloco += 1;
        ({ minuto, indice, espera, destaque } = entrar(roteiro[bloco]));
      }
    }
    if (atual.tipo === 'jornada' && indice > 0) ultimo = atual.lances[Math.min(indice, atual.lances.length) - 1];
  }
  return { bloco, minuto, indice, espera, destaque, ultimo };
}

/** Pula para o fim do bloco atual: a jornada termina na hora, a pausa acaba. */
export function pular(roteiro, estado) {
  const atual = roteiro[estado.bloco];
  if (!atual || atual.tipo === 'tabela') return estado;
  const ultimo = atual.tipo === 'jornada' ? atual.lances[atual.lances.length - 1] ?? estado.ultimo : estado.ultimo;
  return { bloco: estado.bloco + 1, ...entrar(roteiro[estado.bloco + 1]), ultimo };
}

/** Jornada com mais gols, para os números da comentarista no fim da jornada. Empate: a primeira da grade. */
export function partidaEmDestaque(partidas) {
  return partidas.reduce((melhor, p) => (p.gols_mandante + p.gols_visitante > melhor.gols_mandante + melhor.gols_visitante ? p : melhor));
}

/** Escolhe uma das `quantas` variantes de um texto, sempre a mesma para o mesmo lance. */
export function variante(quantas, ...partes) {
  let soma = 0;
  for (const c of partes.join('|')) soma = (soma * 31 + c.charCodeAt(0)) % 100003;
  return (soma % quantas) + 1;
}

/** Variação de posição de cada clube entre duas tabelas: positivo é subir. */
export function variacoes(antes, depois) {
  const posicao = Object.fromEntries(antes.map((l) => [l.clube.id, l.posicao]));
  return Object.fromEntries(depois.map((l) => [l.clube.id, (posicao[l.clube.id] ?? l.posicao) - l.posicao]));
}
