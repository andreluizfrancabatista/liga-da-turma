import { useId, useState } from 'react';
import { api } from '../api.js';
import { Erro, useAcao, useDados } from '../componentes.jsx';
import { numero, t } from '../i18n/index.js';
import { TabelaClassificacao, usePosicoesAnteriores } from '../transmissao.jsx';
import { Partida, Resultados } from './Campeonato.jsx';
import { SupercopaDoAluno } from './Supercopa.jsx';

function EscolherEstado({ estados, aoEscolher }) {
  const { ocupado, erro, executar } = useAcao();
  const [estado, setEstado] = useState('');
  const id = useId();
  const enviar = (evento) => {
    evento.preventDefault();
    executar(async () => aoEscolher(await api('POST', 'aluno/carreira', { estado })));
  };
  return (
    <form className="painel" onSubmit={enviar}>
      <h2>{t('carreira.estado.titulo')}</h2>
      <p>{t('carreira.estado.texto')}</p>
      <div className="campo">
        <label htmlFor={id}>{t('carreira.estado.rotulo')}</label>
        <select id={id} value={estado} onChange={(e) => setEstado(e.target.value)} required>
          <option value="">{t('carreira.estado.escolha')}</option>
          {estados.map((e) => <option key={e.sigla} value={e.sigla}>{e.nome}</option>)}
        </select>
        <small>{t('carreira.estado.ajuda')}</small>
      </div>
      <Erro>{erro}</Erro>
      <button disabled={ocupado || !estado}>{t('carreira.estado.confirmar')}</button>
    </form>
  );
}

function Situacao({ u }) {
  const fechou = u.rodadas_jogadas === u.rodadas_por_fase;
  return (
    <section className="painel">
      <h2>{t('carreira.titulo', { estado: u.nome_estado })}</h2>
      <div className="numeros-carreira">
        <div><small>{t('carreira.divisao')}</small><b>{t('carreira.serie', { serie: u.divisao })}</b><small>{t('carreira.fase', { fase: u.fase })}</small></div>
        <div><small>{t('carreira.rodadas')}</small><b>{u.rodadas_jogadas} / {u.rodadas_por_fase}</b><small>{t('carreira.missoes', { feitas: u.missoes_entregues, total: u.missoes })}</small></div>
        <div><small>{t('carreira.aproveitamento')}</small><b>{numero(u.aproveitamento)}%</b><small>{t('carreira.posicao_xp', { posicao: u.posicao_pelo_xp })}</small></div>
      </div>
      <p>{t('carreira.como_funciona')}</p>
      {u.situacao !== 'pronta' && <p className="aviso">{t(`carreira.situacao.${u.situacao}`)}</p>}
      {fechou && <p className="aviso">{t('carreira.fase_encerrada')}</p>}
    </section>
  );
}

function Festa({ u, aoMudar }) {
  const { ocupado, erro, executar } = useAcao();
  const [cor, setCor] = useState('#FFC72C');
  const [lema, setLema] = useState('');
  if (!u.festa_liberada) return null;
  if (u.festa) {
    return (
      <section className="painel festa" style={{ borderTopColor: u.festa.cor }}>
        <h2>{t('carreira.festa.titulo')}</h2>
        <p className="lema" style={{ color: u.festa.cor }}>{u.festa.lema}</p>
        <p>{t('carreira.festa.feita')}</p>
      </section>
    );
  }
  const enviar = (evento) => {
    evento.preventDefault();
    executar(async () => aoMudar(await api('POST', 'aluno/carreira/festa', { cor, lema })));
  };
  return (
    <form className="painel festa" onSubmit={enviar}>
      <h2>{t('carreira.festa.titulo')}</h2>
      <p>{t('carreira.festa.texto')}</p>
      <div className="campo">
        <label htmlFor="festa-cor">{t('carreira.festa.cor')}</label>
        <input id="festa-cor" type="color" value={cor} onChange={(e) => setCor(e.target.value)} />
      </div>
      <div className="campo">
        <label htmlFor="festa-lema">{t('carreira.festa.lema')}</label>
        <input id="festa-lema" value={lema} minLength={3} maxLength={60} required onChange={(e) => setLema(e.target.value)} />
      </div>
      <Erro>{erro}</Erro>
      <button disabled={ocupado}>{t('carreira.festa.enviar')}</button>
    </form>
  );
}

function Historico({ fases }) {
  const encerradas = fases.filter((f) => f.posicao_final !== null);
  if (encerradas.length === 0) return null;
  return (
    <section className="painel">
      <h2>{t('carreira.historico')}</h2>
      <ul>
        {encerradas.map((f) => (
          <li key={f.numero}>
            {t('carreira.linha_historico', { fase: f.numero, serie: f.divisao, posicao: f.posicao_final })}{' '}
            <b>{t(f.subiu ? 'carreira.subiu' : f.divisao === 'A' ? 'carreira.fim_serie_a' : 'carreira.ficou')}</b>
          </li>
        ))}
      </ul>
    </section>
  );
}

function Conteudo({ u, aoMudar }) {
  const [jogo, setJogo] = useState(null);
  const meuClube = u.clubes[0].id;
  const chave = `carreira-tabela-${u.estado}-${u.fase}`;
  const anteriores = usePosicoesAnteriores(chave, u.tabela, u.jogos.length);
  const clubes = Object.fromEntries(u.clubes.map((c) => [c.id, c]));
  const porJornada = {};
  for (const j of u.jogos) (porJornada[j.jornada] ??= []).push(j);
  const jornadas = Object.entries(porJornada).map(([n, partidas]) => ({ numero: Number(n), publicada: true, partidas }));
  return (
    <>
      <Situacao u={u} />
      <SupercopaDoAluno versao={u.situacao} />
      <Festa u={u} aoMudar={aoMudar} />
      <section className="painel">
        <h2>{t('carreira.tabela', { serie: u.divisao })}</h2>
        <TabelaClassificacao linhas={u.tabela} meuClube={meuClube} anteriores={anteriores} atraso={300} />
        <small>{t('carreira.criterio')}</small>
      </section>
      <section className="painel">
        <h2>{t('campeonato.resultados')}</h2>
        <Resultados jornadas={jornadas} clubes={clubes} meuClube={meuClube} abrir={setJogo} podeAbrir={(p) => p.do_aluno} />
      </section>
      <Historico fases={u.fases} />
      {jogo && <Partida caminho={`aluno/carreira/jogos/${jogo}`} aoFechar={() => setJogo(null)} />}
    </>
  );
}

/** O estadual do aluno: escolha do estado, situação, tabela, resultados e histórico. */
export default function Carreira({ versao }) {
  const { dados, erro, setDados } = useDados('aluno/carreira', { versao, intervalo: 10000 });
  if (!dados) return erro ? <Erro>{erro}</Erro> : <p>{t('geral.carregando')}</p>;
  if (!dados.universo) return <EscolherEstado estados={dados.estados_livres} aoEscolher={setDados} />;
  return <Conteudo key={`${dados.universo.fase}-${dados.universo.jogos.length}`} u={dados.universo} aoMudar={setDados} />;
}
