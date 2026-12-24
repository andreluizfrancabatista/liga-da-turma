import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api } from '../api.js';
import { registrar } from '../estatisticas.js';
import { Campo, Erro, Janela, Pagina, useAcao } from '../componentes.jsx';
import { data, t } from '../i18n/index.js';

// Cada aluno joga no seu estadual: o número de clubes da liga só garante vaga para a turma toda
const TAMANHO = 28;

export function CamposConfiguracao({ valores = {} }) {
  return (
    <Campo name="supercopa_k" type="number" min={1} max={3} step={0.5} rotulo={t('ligas.supercopa_k')}
      ajuda={t('ligas.supercopa_k_ajuda')} defaultValue={valores.supercopa_k ?? 2} />
  );
}

/** `criando`: a liga nova nasce com vagas para a turma toda. */
export function lerConfiguracao({ supercopa_k }, { criando = false } = {}) {
  return { supercopa_k: Number(supercopa_k), ...(criando && { tamanho: TAMANHO }) };
}

function Lista({ ligas }) {
  return (
    <ul className="lista-ligas">
      {ligas.map((l) => (
        <li key={l.id}>
          <Link to={`/professor/ligas/${l.id}`}>{l.nome}</Link>
          <span className={`etiqueta ${l.status}`}>{t(`status.${l.status}`)}</span>
          <small>{t('ligas.resumo', { alunos: l.total_alunos, clubes: l.total_clubes })}</small>
          {l.excluir_em && <small>{t('ligas.excluir_em', { data: data(l.excluir_em) })}</small>}
          <code>{l.codigo}</code>
        </li>
      ))}
    </ul>
  );
}

export default function Ligas() {
  const navegar = useNavigate();
  const [ligas, setLigas] = useState(null);
  const [criando, setCriando] = useState(false);
  const { erro, setErro } = useAcao();
  useEffect(() => {
    api('GET', 'ligas').then(setLigas, (e) =>
      e.codigo === 'nao_autenticado' ? navegar('/professor/login', { replace: true }) : setErro(e.message));
  }, [navegar, setErro]);
  const sair = async () => {
    await api('POST', 'professor/logout').catch(() => {});
    navegar('/');
  };
  const criar = async ({ nome, ...campos }) => {
    const liga = await api('POST', 'ligas', { nome, configuracoes: lerConfiguracao(campos, { criando: true }) });
    registrar('liga_criada');
    navegar(`/professor/ligas/${liga.id}`);
  };
  if (!ligas) return <Pagina fundo="estudio">{erro ? <Erro>{erro}</Erro> : <p>{t('geral.carregando')}</p>}</Pagina>;
  const arquivadas = ligas.filter((l) => l.status === 'arquivada');
  const atuais = ligas.filter((l) => l.status !== 'arquivada');
  return (
    <Pagina fundo="estudio" contexto={t('login_professor.titulo')} aoSair={sair}>
      <div className="titulo-acao">
        <h1>{t('ligas.titulo')}</h1>
        <button type="button" onClick={() => setCriando(true)}>{t('ligas.nova')}</button>
      </div>
      <section className="painel">{atuais.length ? <Lista ligas={atuais} /> : <p>{t('ligas.vazio')}</p>}</section>
      {arquivadas.length > 0 && (
        <details className="painel">
          <summary>{t('ligas.ver_arquivadas', { total: arquivadas.length })}</summary>
          <Lista ligas={arquivadas} />
        </details>
      )}
      {criando && (
        <Janela titulo={t('ligas.nova')} acao={t('ligas.criar')} aoConfirmar={criar} aoFechar={() => setCriando(false)}>
          <Campo name="nome" rotulo={t('ligas.nome')} placeholder={t('ligas.nome_exemplo')} minLength={3} maxLength={100} autoFocus />
          <CamposConfiguracao />
        </Janela>
      )}
    </Pagina>
  );
}
