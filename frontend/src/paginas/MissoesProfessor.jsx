import { useState } from 'react';
import { api } from '../api.js';
import { Erro, Janela, useAcao, useDados } from '../componentes.jsx';
import { data, numero, t } from '../i18n/index.js';

/** Liberar a próxima missão, encerrar prazos e homologar o semestre (modo carreira). */
export function PainelMissoes({ liga }) {
  const url = `ligas/${liga.id}`;
  const { dados, erro, setDados } = useDados(`${url}/missoes`, { intervalo: 15000 });
  const { ocupado, erro: erroAcao, executar } = useAcao();
  const [janela, setJanela] = useState(null);
  if (!dados) return erro ? <Erro>{erro}</Erro> : <p>{t('geral.carregando')}</p>;
  const agir = (metodo, caminho) => async () => setDados(await api(metodo, `${url}/${caminho}`));
  return (
    <section className="painel">
      <h2>{t('missoes_prof.titulo')}</h2>
      <p>{t('missoes_prof.texto', { alunos: dados.alunos_com_estado })}</p>
      <div className="botoes">
        {dados.proxima && liga.status === 'ativa' && (
          <button type="button" disabled={ocupado} onClick={() => executar(agir('POST', 'missoes'))}>
            {t('missoes_prof.liberar', { numero: dados.missoes.length + 1, modulo: t(`modulos.${dados.proxima}.titulo`) })}
          </button>
        )}
        {!dados.homologada && liga.status === 'ativa' && (
          <button type="button" className="secundario" onClick={() => setJanela('homologar')}>{t('missoes_prof.homologar')}</button>
        )}
      </div>
      {dados.homologada && <p className="aviso">{t('missoes_prof.homologada')}</p>}
      <Erro>{erroAcao}</Erro>
      <div className="rolagem">
        <table>
          <thead>
            <tr>
              <th className="numero">{t('missoes_prof.numero')}</th><th>{t('missoes_prof.modulo')}</th>
              <th className="numero">XP</th><th>{t('missoes_prof.liberada')}</th>
              <th className="numero">{t('missoes_prof.entregas')}</th><th>{t('missoes_prof.prazo')}</th>
            </tr>
          </thead>
          <tbody>
            {dados.missoes.map((m) => (
              <tr key={m.numero}>
                <td className="numero">{m.numero}</td><td>{t(`modulos.${m.modulo}.titulo`)}</td>
                <td className="numero">{m.xp}</td><td>{data(m.liberada_em)}</td>
                <td className="numero">{m.entregas} / {dados.alunos_com_estado}</td>
                <td>
                  {m.prazo_aberto ? (
                    <button type="button" className="secundario pequeno" disabled={ocupado}
                      onClick={() => setJanela(m.numero)}>{t('missoes_prof.encerrar')}</button>
                  ) : t('missoes_prof.encerrado')}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {janela === 'homologar' && (
        <Janela titulo={t('missoes_prof.homologar')} texto={t('missoes_prof.homologar_texto')} acao={t('missoes_prof.homologar')}
          aoConfirmar={async () => { await api('POST', `${url}/homologar`); setDados(await api('GET', `${url}/missoes`)); setJanela(null); }}
          aoFechar={() => setJanela(null)} />
      )}
      {typeof janela === 'number' && (
        <Janela titulo={t('missoes_prof.encerrar')} texto={t('missoes_prof.encerrar_texto', { numero: janela })} acao={t('missoes_prof.encerrar')}
          aoConfirmar={async () => { await agir('POST', `missoes/${janela}/encerrar`)(); setJanela(null); }}
          aoFechar={() => setJanela(null)} />
      )}
    </section>
  );
}

/** Um estadual por aluno: série, aproveitamento e situação. */
export function Carreiras({ liga }) {
  const { dados, erro } = useDados(`ligas/${liga.id}/carreira`, { intervalo: 30000 });
  if (!dados) return erro ? <Erro>{erro}</Erro> : <p>{t('geral.carregando')}</p>;
  return (
    <section className="painel">
      <h2>{t('missoes_prof.carreiras')}</h2>
      {dados.length === 0 ? <p>{t('missoes_prof.sem_carreiras')}</p> : (
        <div className="rolagem">
          <table>
            <thead>
              <tr>
                <th>{t('missoes_prof.aluno')}</th><th>{t('missoes_prof.estado')}</th><th>{t('missoes_prof.serie')}</th>
                <th className="numero">{t('missoes_prof.missoes')}</th><th className="numero">{t('missoes_prof.aproveitamento')}</th>
                <th className="numero">{t('missoes_prof.posicao')}</th><th className="numero">{t('missoes_prof.caixa')}</th><th>{t('missoes_prof.situacao')}</th>
              </tr>
            </thead>
            <tbody>
              {dados.map((u) => (
                <tr key={u.estado}>
                  <td>{u.aluno}</td><td>{u.nome_estado}</td><td>{t('carreira.serie', { serie: u.divisao })}</td>
                  <td className="numero">{u.missoes_entregues}</td><td className="numero">{numero(u.aproveitamento)}%</td>
                  <td className="numero">{u.posicao_pelo_xp}º</td>
                  <td className="numero">{new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL', maximumFractionDigits: 0 }).format(u.caixa)}</td>
                  <td>{t(`missoes_prof.situacoes.${u.situacao}`)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
