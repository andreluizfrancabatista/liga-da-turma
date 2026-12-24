/** Tabela de classificação animada, como numa transmissão de TV. */
import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { Escudo } from './componentes.jsx';
import { t } from './i18n/index.js';

const semMovimento = () => typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

function lerLocal(chave) {
  try {
    return JSON.parse(localStorage.getItem(chave));
  } catch {
    return null;
  }
}

function gravarLocal(chave, valor) {
  try {
    localStorage.setItem(chave, JSON.stringify(valor));
  } catch {
    // Navegador sem armazenamento local: a animação só não se lembra do que já mostrou
  }
}

const COLUNAS = [
  ['j', 'jogos'], ['v', 'vitorias'], ['e', 'empates'], ['d', 'derrotas'], ['gp', 'gols_pro'], ['gc', 'gols_contra'], ['sg', 'saldo'],
];

function Variacao({ valor }) {
  if (valor === undefined) return null;
  if (valor === 0) return <span className="variacao igual" aria-label={t('campeonato.manteve')}>=</span>;
  const sobe = valor > 0;
  return (
    <span className={`variacao ${sobe ? 'sobe' : 'desce'}`} aria-label={t(sobe ? 'campeonato.subiu' : 'campeonato.desceu', { total: Math.abs(valor) })}>
      {sobe ? '▲' : '▼'}{Math.abs(valor)}
    </span>
  );
}

/**
 * Classificação com as linhas deslizando das posições anteriores para as novas.
 * `anteriores`: posição anterior de cada clube ({ id: posição }); sem ela, não há animação nem setas.
 */
export function TabelaClassificacao({ linhas, meuClube, anteriores, atraso = 0, duracao = 1400 }) {
  const corpo = useRef(null);
  useLayoutEffect(() => {
    if (!anteriores || !corpo.current || semMovimento()) return;
    const filas = [...corpo.current.rows];
    const altura = filas[0]?.getBoundingClientRect().height ?? 0;
    for (const fila of filas) {
      const antes = anteriores[fila.dataset.id];
      const agora = Number(fila.dataset.posicao);
      if (!antes || antes === agora || !fila.animate) continue;
      fila.animate(
        [{ transform: `translateY(${(antes - agora) * altura}px)` }, { transform: 'none' }],
        { duration: duracao, delay: atraso, easing: 'cubic-bezier(.3, .7, .2, 1)', fill: 'backwards' },
      );
    }
  }, [linhas, anteriores, atraso, duracao]);
  return (
    <div className="rolagem">
      <table className="classificacao">
        <thead>
          <tr>
            <th className="pos">{t('campeonato.pos')}</th>
            {anteriores && <th><span className="visualmente-oculto">{t('campeonato.variacao')}</span></th>}
            <th>{t('campeonato.clube')}</th>
            <th className="numero"><abbr title={t('campeonato.p_longo')}>{t('campeonato.p')}</abbr></th>
            {COLUNAS.map(([sigla]) => <th key={sigla} className="numero"><abbr title={t(`campeonato.${sigla}_longo`)}>{t(`campeonato.${sigla}`)}</abbr></th>)}
            <th>{t('campeonato.ultimos')}</th>
          </tr>
        </thead>
        <tbody ref={corpo}>
          {linhas.map((l) => (
            <tr key={l.clube.id} data-id={l.clube.id} data-posicao={l.posicao} className={l.clube.id === meuClube ? 'meu' : undefined}>
              <td className="pos"><b>{l.posicao}</b></td>
              {anteriores && <td><Variacao valor={anteriores[l.clube.id] === undefined ? undefined : anteriores[l.clube.id] - l.posicao} /></td>}
              <td className="nome-clube"><Escudo clube={l.clube} /> {l.clube.nome}</td>
              <td className="numero pontos">{l.pontos}</td>
              {COLUNAS.map(([sigla, campo]) => <td key={sigla} className="numero">{l[campo]}</td>)}
              <td className="ultimos">{l.ultimos.map((r, i) => <span key={i} className={`resultado ${r}`}>{r}</span>)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/**
 * Posições da última vez que esta tabela foi vista neste navegador. Muda só quando chegam jornadas novas,
 * para a tabela animar uma vez a cada publicação.
 */
export function usePosicoesAnteriores(chave, linhas, jornadas) {
  const [anteriores] = useState(() => {
    const salvo = lerLocal(chave);
    return salvo && salvo.jornadas < jornadas ? salvo.posicoes : null;
  });
  useEffect(() => {
    const salvo = lerLocal(chave);
    if (!salvo || salvo.jornadas !== jornadas) {
      gravarLocal(chave, { jornadas, posicoes: Object.fromEntries(linhas.map((l) => [l.clube.id, l.posicao])) });
    }
  }, [chave, linhas, jornadas]);
  return anteriores;
}
