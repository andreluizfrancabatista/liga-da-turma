import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api } from '../api.js';
import { registrar } from '../estatisticas.js';
import { Campo, Erro, Janela, Pagina, useAcao } from '../componentes.jsx';
import { data, t } from '../i18n/index.js';

export function CamposConfiguracao({ valores = { tamanho: 20, bots_reserva: 2 } }) {
  return (
    <>
      <Campo name="tamanho" type="number" min={4} max={60} step={2} rotulo={t('ligas.tamanho')} ajuda={t('ligas.tamanho_ajuda')} defaultValue={valores.tamanho} />
      <Campo name="bots_reserva" type="number" min={0} max={10} rotulo={t('ligas.reserva')} ajuda={t('ligas.reserva_ajuda')} defaultValue={valores.bots_reserva} />
    </>
  );
}

export function lerConfiguracao({ tamanho, bots_reserva }) {
  return { tamanho: Number(tamanho), bots_reserva: Number(bots_reserva), modo: 'carreira' };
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
    const liga = await api('POST', 'ligas', { nome, configuracoes: lerConfiguracao(campos) });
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
