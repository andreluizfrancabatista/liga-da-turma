import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  avancar, inicio, MINUTOS, montarRoteiro, PAUSA, partidaEmDestaque, placares, pular, SEGUNDOS_POR_MINUTO, variacoes, variante,
} from '../src/telao/roteiro.js';

const clube = (id) => ({ id, nome: `Clube ${id}` });
const gol = (minuto, lado) => ({ minuto, tipo: 'gol', lado, jogador: 'Fulano' });

const TELAO = {
  jornadas: [
    {
      numero: 4,
      partidas: [
        { id: 1, mandante: clube(1), visitante: clube(2), gols_mandante: 2, gols_visitante: 1,
          lances: [gol(10, 'mandante'), { minuto: 30, tipo: 'trave', lado: 'visitante' }, gol(30, 'visitante'), gol(90, 'mandante')] },
        { id: 2, mandante: clube(3), visitante: clube(4), gols_mandante: 0, gols_visitante: 1,
          lances: [gol(30, 'visitante'), { minuto: 60, tipo: 'lesao', lado: 'mandante' }] },
      ],
    },
    {
      numero: 5,
      partidas: [{ id: 3, mandante: clube(2), visitante: clube(1), gols_mandante: 0, gols_visitante: 0, lances: [] }],
    },
  ],
};

function transmitir(passo) {
  const roteiro = montarRoteiro(TELAO);
  let estado = inicio(roteiro);
  let tempo = 0;
  const destaques = [];
  while (roteiro[estado.bloco].tipo !== 'tabela' && tempo < 1000) {
    const antes = estado.destaque;
    estado = avancar(roteiro, estado, passo);
    tempo += passo;
    if (estado.destaque && estado.destaque !== antes) destaques.push({ bloco: estado.bloco, ...estado.destaque });
  }
  return { roteiro, estado, tempo, destaques };
}

test('o roteiro tem abertura, cada jornada com o seu fim e a tabela', () => {
  const tipos = montarRoteiro(TELAO).map((b) => b.tipo);
  assert.deepEqual(tipos, ['abertura', 'jornada', 'fim_jornada', 'jornada', 'fim_jornada', 'tabela']);
});

test('cada gol tem o seu destaque, mesmo dois no mesmo minuto, e o intervalo aparece uma vez por jornada', () => {
  for (const passo of [0.05, 0.3, 1.7]) {
    const { destaques, tempo } = transmitir(passo);
    const gols = destaques.filter((d) => d.tipo === 'gol').map((d) => `${d.minuto}-${d.partida}`);
    assert.deepEqual(gols, ['10-0', '30-0', '30-1', '90-0'], `passo ${passo}`);
    assert.equal(destaques.filter((d) => d.tipo === 'intervalo').length, 2, `passo ${passo}`);
    const esperado = PAUSA.abertura + 2 * (MINUTOS * SEGUNDOS_POR_MINUTO + PAUSA.intervalo + PAUSA.fim_jornada) + 4 * PAUSA.gol;
    assert.ok(Math.abs(tempo - esperado) <= passo + 1e-6, `passo ${passo}: ${tempo} contra ${esperado}`);
  }
});

test('o placar acompanha os lances já mostrados', () => {
  const [, jornada] = montarRoteiro(TELAO);
  assert.deepEqual(placares(jornada, 0), [[0, 0], [0, 0]]);
  assert.deepEqual(placares(jornada, 3), [[1, 1], [0, 0]]);
  assert.deepEqual(placares(jornada, 4), [[1, 1], [0, 1]]);
  assert.deepEqual(placares(jornada, jornada.lances.length), [[2, 1], [0, 1]]);
});

test('pular termina o bloco atual e chega à tabela', () => {
  const roteiro = montarRoteiro(TELAO);
  let estado = inicio(roteiro);
  const visitados = [];
  while (roteiro[estado.bloco].tipo !== 'tabela') {
    visitados.push(roteiro[estado.bloco].tipo);
    estado = pular(roteiro, estado);
  }
  assert.equal(visitados.length, 5);
  assert.equal(pular(roteiro, estado), estado);
  const meio = avancar(roteiro, pular(roteiro, inicio(roteiro)), 3);
  assert.equal(pular(roteiro, meio).ultimo.tipo, 'gol');
});

test('destaque da jornada, variantes e variações de posição', () => {
  assert.equal(partidaEmDestaque(TELAO.jornadas[0].partidas).id, 1);
  const v = variante(4, 'gol', 10, 'Fulano');
  assert.ok(v >= 1 && v <= 4);
  assert.equal(variante(4, 'gol', 10, 'Fulano'), v);
  const linha = (id, posicao) => ({ clube: { id }, posicao });
  assert.deepEqual(variacoes([linha(1, 1), linha(2, 2)], [linha(2, 1), linha(1, 2)]), { 2: 1, 1: -1 });
});

test('todas as falas do narrador existem', async () => {
  const { FALAS } = await import('../src/telao/roteiro.js');
  const { t } = await import('../src/i18n/index.js');
  for (const [tipo, quantas] of Object.entries(FALAS)) {
    for (let n = 1; n <= quantas; n += 1) assert.notEqual(t(`telao.narracao.${tipo}_${n}`), `telao.narracao.${tipo}_${n}`);
    assert.equal(t(`telao.narracao.${tipo}_${quantas + 1}`), `telao.narracao.${tipo}_${quantas + 1}`, `${tipo} tem mais falas que FALAS diz`);
  }
});
