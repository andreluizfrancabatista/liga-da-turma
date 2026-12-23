import { useState } from 'react';
import { Erro, useDados } from '../componentes.jsx';
import { numero, t } from '../i18n/index.js';
import { Relatorio, Tarefas } from './Atividade.jsx';

const FESTA = 15;

function situacao(m) {
  if (m.entregue) return m.atrasada ? 'entregue_atrasada' : 'entregue';
  return m.prazo_aberto ? 'aberta' : 'prazo_encerrado';
}

function Lista({ missoes, atual, aoEscolher }) {
  return (
    <ol className="lista-missoes">
      {missoes.map((m) => (
        <li key={m.numero}>
          <button type="button" className={m.numero === atual ? 'missao atual' : 'missao'} onClick={() => aoEscolher(m.numero)}>
            <span className="numero-missao">{m.numero}</span>
            <span>
              <b>{t(`modulos.${m.modulo}.titulo`)}</b>
              <small>
                {t(`missoes.situacao.${situacao(m)}`)}
                {m.xp > 0 && ` · ${t('missoes.xp', { obtido: numero(m.xp_obtido), xp: m.xp })}`}
              </small>
            </span>
          </button>
        </li>
      ))}
    </ol>
  );
}

function Detalhe({ numero: n, versao }) {
  const { dados, erro, setDados } = useDados(`aluno/atividade?missao=${n}`, { versao });
  if (n === FESTA) return <section className="painel"><p>{t('missoes.festa')}</p></section>;
  if (!dados) return erro ? <Erro>{erro}</Erro> : <p>{t('geral.carregando')}</p>;
  return (
    <>
      {!dados.prazo_aberto && <p className="aviso">{t('missoes.prazo_encerrado')}</p>}
      <Tarefas atividade={dados} />
      {dados.prazo_aberto
        ? <Relatorio key={`r-${n}-${dados.relatorio?.id}`} relatorio={dados.relatorio} aoMudar={setDados} consulta={`?missao=${n}`} />
        : dados.relatorio && <section className="painel"><h2>{t('atividade.relatorio')}</h2><p className="texto-livre">{dados.relatorio.texto}</p></section>}
    </>
  );
}

/** As missões liberadas pelo professor. Cada entrega completa faz a próxima rodada do estadual acontecer. */
export default function Missoes({ versao, topo }) {
  const { dados, erro } = useDados('aluno/missoes', { versao, intervalo: 10000 });
  const [escolhida, setEscolhida] = useState(null);
  if (!dados) return erro ? <Erro>{erro}</Erro> : <p>{t('geral.carregando')}</p>;
  if (dados.length === 0) return <section className="painel"><p>{t('missoes.nenhuma')}</p></section>;
  const pendente = dados.find((m) => !m.entregue && m.numero !== FESTA) ?? dados.at(-1);
  const atual = escolhida ?? pendente.numero;
  return (
    <>
      <section className="painel">
        <h2>{t('missoes.titulo')}</h2>
        <p>{t('missoes.texto')}</p>
        <Lista missoes={dados} atual={atual} aoEscolher={setEscolhida} />
      </section>
      {topo}
      <Detalhe key={atual} numero={atual} versao={versao} />
    </>
  );
}
