import { useState } from 'react';
import { Erro, Escudo, Janela, useDados } from '../componentes.jsx';
import { t } from '../i18n/index.js';

const COLUNAS = [
  ['p', 'pontos'], ['j', 'jogos'], ['v', 'vitorias'], ['e', 'empates'], ['d', 'derrotas'],
  ['gp', 'gols_pro'], ['gc', 'gols_contra'], ['sg', 'saldo'],
];

function Tabela({ linhas, meuClube }) {
  return (
    <div className="rolagem">
      <table className="classificacao">
        <thead>
          <tr>
            <th>{t('campeonato.pos')}</th>
            <th>{t('campeonato.clube')}</th>
            {COLUNAS.map(([sigla]) => <th key={sigla} className="numero"><abbr title={t(`campeonato.${sigla}_longo`)}>{t(`campeonato.${sigla}`)}</abbr></th>)}
            <th>{t('campeonato.ultimos')}</th>
          </tr>
        </thead>
        <tbody>
          {linhas.map((l) => (
            <tr key={l.clube.id} className={l.clube.id === meuClube ? 'meu' : undefined}>
              <td className="numero">{l.posicao}</td>
              <td className="nome-clube"><Escudo clube={l.clube} /> {l.clube.nome}</td>
              {COLUNAS.map(([sigla, campo]) => <td key={sigla} className="numero">{l[campo]}</td>)}
              <td className="ultimos">{l.ultimos.map((r, i) => <span key={i} className={`resultado ${r}`}>{r}</span>)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function descreverLance(e, nomes) {
  const nome = nomes[e.jogador_id];
  if (e.tipo !== 'finalizacao') return t(`partida.${e.tipo}`, { nome });
  if (e.origem === 'penalti') return t('partida.gol_penalti', { nome });
  if (e.assistencia_id) return t('partida.gol_assistencia', { nome, garcom: nomes[e.assistencia_id] });
  return t('partida.gol', { nome });
}

const NUMEROS = ['posse', 'finalizacoes', 'no_alvo', 'xg', 'passes_certos', 'escanteios', 'faltas', 'amarelos'];
const decimal = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 2 });

function Partida({ caminho, aoFechar }) {
  const { dados: p, erro } = useDados(caminho);
  if (!p) return <Janela titulo={erro ? '' : t('geral.carregando')} aoFechar={aoFechar}><Erro>{erro}</Erro></Janela>;
  const lances = p.eventos.filter((e) => e.resultado === 'gol' || ['cartao_vermelho', 'lesao'].includes(e.tipo));
  const { mandante, visitante } = p.estatisticas;
  return (
    <Janela key={p.id} larga aoFechar={aoFechar}
      titulo={`${p.mandante.nome} ${p.gols_mandante} x ${p.gols_visitante} ${p.visitante.nome}`}>
      <h3>{t('partida.lances')}</h3>
      {lances.length === 0 && <p>{t('partida.sem_lances')}</p>}
      <ul className="lances">
        {lances.map((e, i) => (
          <li key={i} className={e.resultado === 'gol' ? 'gol' : undefined}>
            <span className="minuto">{e.minuto}&prime;</span> <Escudo clube={p[e.lado]} /> {descreverLance(e, p.jogadores)}
          </li>
        ))}
      </ul>
      <h3>{t('partida.numeros')}</h3>
      <table className="comparacao">
        <thead><tr><th className="numero">{p.mandante.nome}</th><th /><th>{p.visitante.nome}</th></tr></thead>
        <tbody>
          {NUMEROS.map((n) => (
            <tr key={n}>
              <td className="numero">{decimal.format(mandante[n])}</td>
              <th scope="row">{t(`partida.${n}`)}</th>
              <td>{decimal.format(visitante[n])}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </Janela>
  );
}

function Resultados({ jornadas, clubes, meuClube, abrir }) {
  const [escolhida, setEscolhida] = useState(null);
  const ultima = jornadas.length - 1;
  const indice = Math.min(escolhida ?? ultima, ultima);
  const jornada = jornadas[indice];
  if (!jornada) return <p>{t('campeonato.vazio')}</p>;
  return (
    <>
      <div className="navegar-jornada">
        <button type="button" className="secundario" aria-label={t('campeonato.anterior')} disabled={indice === 0} onClick={() => setEscolhida(indice - 1)}>&lsaquo;</button>
        <strong>{t('campeonato.jornada', { numero: jornada.numero })}</strong>
        <button type="button" className="secundario" aria-label={t('campeonato.proxima')} disabled={indice === ultima} onClick={() => setEscolhida(indice + 1)}>&rsaquo;</button>
        {!jornada.publicada && <span className="etiqueta destaque">{t('campeonato.oculta')}</span>}
      </div>
      <ul className="resultados">
        {jornada.partidas.map((p) => {
          const casa = clubes[p.mandante_id];
          const fora = clubes[p.visitante_id];
          const meu = [p.mandante_id, p.visitante_id].includes(meuClube);
          return (
            <li key={p.id}>
              <button type="button" className={meu ? 'placar meu' : 'placar'} onClick={() => abrir(p.id)}
                aria-label={t('campeonato.ver', { casa: casa.nome, fora: fora.nome, gols_casa: p.gols_mandante, gols_fora: p.gols_visitante })}>
                <span className="casa">{casa.nome} <Escudo clube={casa} /></span>
                <b>{p.gols_mandante} x {p.gols_visitante}</b>
                <span><Escudo clube={fora} /> {fora.nome}</span>
              </button>
            </li>
          );
        })}
      </ul>
    </>
  );
}

/** Classificação e resultados. `base` é "aluno" ou "ligas/<id>"; `versao` muda quando há resultados novos. */
export default function Campeonato({ base, versao, meuClube }) {
  const { dados, erro } = useDados(`${base}/campeonato`, { versao });
  const [partida, setPartida] = useState(null);
  if (!dados) return erro ? <Erro>{erro}</Erro> : <p>{t('geral.carregando')}</p>;
  const clubes = Object.fromEntries(dados.tabela.map((l) => [l.clube.id, l.clube]));
  return (
    <>
      <section className="painel">
        <h2>{t('campeonato.resultados')}</h2>
        {/* A chave volta para a última jornada quando saem resultados novos */}
        <Resultados key={dados.jornadas.length} jornadas={dados.jornadas} clubes={clubes} meuClube={meuClube} abrir={setPartida} />
      </section>
      <section className="painel">
        <h2>{t('campeonato.tabela')}</h2>
        <Tabela linhas={dados.tabela} meuClube={meuClube} />
        <small>{t('campeonato.criterio')}</small>
      </section>
      {partida && <Partida caminho={`${base}/partidas/${partida}`} aoFechar={() => setPartida(null)} />}
    </>
  );
}
