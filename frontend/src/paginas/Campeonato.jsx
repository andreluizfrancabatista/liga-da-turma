import { useState } from 'react';
import { Arte } from '../arte.jsx';
import { Comparacao, Erro, Escudo, Janela, useDados } from '../componentes.jsx';
import { t } from '../i18n/index.js';
import { TabelaClassificacao, usePosicoesAnteriores } from '../transmissao.jsx';

const ICONES = { gol: 'gol', cartao_vermelho: 'cartao-vermelho', lesao: 'lesao' };

function descreverLance(e, nomes) {
  const nome = nomes[e.jogador_id];
  if (e.tipo !== 'finalizacao') return t(`partida.${e.tipo}`, { nome });
  if (e.origem === 'penalti') return t('partida.gol_penalti', { nome });
  if (e.assistencia_id) return t('partida.gol_assistencia', { nome, garcom: nomes[e.assistencia_id] });
  return t('partida.gol', { nome });
}

const NUMEROS = ['posse', 'finalizacoes', 'no_alvo', 'xg', 'passes_certos', 'escanteios', 'faltas', 'amarelos'];

export function Partida({ caminho, aoFechar }) {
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
            <span className="minuto">{e.minuto}&prime;</span>
            <Arte caminho={`icones/${ICONES[e.resultado === 'gol' ? 'gol' : e.tipo]}.png`} largura={128} altura={128} className="icone" />
            <Escudo clube={p[e.lado]} /> <span>{descreverLance(e, p.jogadores)}</span>
          </li>
        ))}
      </ul>
      <h3>{t('partida.numeros')}</h3>
      <div className="comparacao-topo"><span>{p.mandante.nome}</span><span>{p.visitante.nome}</span></div>
      <Comparacao cores={['var(--eletrico)', 'var(--amarelo)']}
        linhas={NUMEROS.map((n) => ({ rotulo: t(`partida.${n}`), casa: mandante[n], fora: visitante[n] }))} />
    </Janela>
  );
}

export function Resultados({ jornadas, clubes, meuClube, abrir, podeAbrir = () => true }) {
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
          const conteudo = (
            <>
              <span className="casa">{casa.nome} <Escudo clube={casa} /></span>
              <b>{p.gols_mandante} x {p.gols_visitante}</b>
              <span><Escudo clube={fora} /> {fora.nome}</span>
            </>
          );
          return (
            <li key={p.id}>
              {podeAbrir(p) ? (
                <button type="button" className={meu ? 'placar meu' : 'placar'} onClick={() => abrir(p.id)}
                  aria-label={t('campeonato.ver', { casa: casa.nome, fora: fora.nome, gols_casa: p.gols_mandante, gols_fora: p.gols_visitante })}>
                  {conteudo}
                </button>
              ) : <div className="placar">{conteudo}</div>}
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
  if (!dados) return erro ? <Erro>{erro}</Erro> : <p>{t('geral.carregando')}</p>;
  // A chave remonta a tela quando saem jornadas novas: a tabela anima a partir das posições anteriores
  return <Conteudo key={dados.jornadas.length} base={base} dados={dados} meuClube={meuClube} />;
}

function Conteudo({ base, dados, meuClube }) {
  const [partida, setPartida] = useState(null);
  const anteriores = usePosicoesAnteriores(`liga-tabela-${base}`, dados.tabela, dados.jornadas.length);
  const clubes = Object.fromEntries(dados.tabela.map((l) => [l.clube.id, l.clube]));
  return (
    <>
      <section className="painel">
        <h2>{t('campeonato.tabela')}</h2>
        <TabelaClassificacao linhas={dados.tabela} meuClube={meuClube} anteriores={anteriores} atraso={300} />
        <small>{t('campeonato.criterio')}</small>
      </section>
      <section className="painel">
        <h2>{t('campeonato.resultados')}</h2>
        <Resultados jornadas={dados.jornadas} clubes={clubes} meuClube={meuClube} abrir={setPartida} />
      </section>
      {partida && <Partida caminho={`${base}/partidas/${partida}`} aoFechar={() => setPartida(null)} />}
    </>
  );
}
