import { useState } from 'react';
import { api } from '../api.js';
import { Campo, Erro, Janela, useAcao, useDados } from '../componentes.jsx';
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
      {dados.relatorios_para_corrigir > 0 && (
        <p className="aviso">{t('missoes_prof.para_corrigir', { total: dados.relatorios_para_corrigir })}</p>
      )}
      <h3>{t('missoes_prof.plano')}</h3>
      <div className="rolagem">
        <table className="plano-missoes">
          <thead>
            <tr>
              <th className="numero">{t('missoes_prof.numero')}</th><th>{t('missoes_prof.fase')}</th><th>{t('missoes_prof.modulo')}</th>
              <th className="numero">XP</th><th>{t('missoes_prof.situacao_missao')}</th>
              <th className="numero">{t('missoes_prof.entregas')}</th><th className="numero">{t('missoes_prof.a_corrigir')}</th><th />
            </tr>
          </thead>
          <tbody>
            {dados.plano.map((m) => (
              <tr key={m.numero} className={`missao-${m.situacao}`}>
                <td className="numero">{m.numero}</td>
                <td>{t('missoes_prof.fase_n', { fase: m.fase })}</td>
                <td>
                  <b>{t(`modulos.${m.modulo}.titulo`)}</b>
                  <small className="conteudo-missao">{t(`modulos.${m.modulo}.conteudo`)}</small>
                </td>
                <td className="numero">{m.xp}</td>
                <td>
                  <span className={`etiqueta situacao-${m.situacao}`}>{t(`missoes_prof.situacoes_missao.${m.situacao}`)}</span>
                  {m.liberada_em && <small className="conteudo-missao">{t('missoes_prof.liberada_em', { data: data(m.liberada_em) })}</small>}
                </td>
                <td className="numero">{m.liberada_em ? `${m.entregas} / ${dados.alunos_com_estado}` : '-'}</td>
                <td className="numero">{m.liberada_em ? m.relatorios_para_corrigir : '-'}</td>
                <td>
                  {m.situacao === 'prazo_aberto' && (
                    <button type="button" className="secundario pequeno" disabled={ocupado}
                      onClick={() => setJanela(m.numero)}>{t('missoes_prof.encerrar')}</button>
                  )}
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
const reais = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL', maximumFractionDigits: 0 });

/** Pedidos de empréstimo ao banco: o professor aprova com o valor pedido ou outro, ou recusa. */
export function Emprestimos({ liga }) {
  const url = `ligas/${liga.id}/emprestimos`;
  const { dados, erro, setDados } = useDados(url, { intervalo: 30000 });
  const [respondendo, setRespondendo] = useState(null);
  if (!dados) return erro ? <Erro>{erro}</Erro> : null;
  const pendentes = dados.filter((p) => p.status === 'pendente');
  const respondidos = dados.filter((p) => p.status !== 'pendente');
  const responder = (aprovar) => async ({ valor, resposta }) => {
    setDados(await api('POST', `${url}/${respondendo.id}`, {
      aprovar, resposta: resposta || null, ...(aprovar && valor && { valor: Number(valor) }),
    }));
    setRespondendo(null);
  };
  return (
    <section className="painel">
      <h2>{t('banco.titulo', { total: pendentes.length })}</h2>
      {pendentes.length === 0 ? <p>{t('banco.nenhum')}</p> : (
        <ul className="emprestimos">
          {pendentes.map((p) => (
            <li key={p.id} className="emprestimo pendente">
              <div><b>{p.aluno} ({p.clube})</b><small>{data(p.criado_em)}</small></div>
              <p>{t('banco.pede', { valor: reais.format(p.valor_pedido), caixa: reais.format(p.caixa) })}</p>
              <p className="justificativa">{p.justificativa}</p>
              <div className="botoes">
                <button type="button" onClick={() => setRespondendo({ ...p, aprovar: true })}>{t('banco.aprovar')}</button>
                <button type="button" className="secundario" onClick={() => setRespondendo({ ...p, aprovar: false })}>{t('banco.recusar')}</button>
              </div>
            </li>
          ))}
        </ul>
      )}
      {respondidos.length > 0 && (
        <details>
          <summary>{t('banco.historico', { total: respondidos.length })}</summary>
          <div className="rolagem">
            <table>
              <thead>
                <tr><th>{t('missoes_prof.aluno')}</th><th className="numero">{t('banco.pedido')}</th><th>{t('banco.decisao')}</th><th className="numero">{t('banco.concedido')}</th><th>{t('banco.resposta')}</th></tr>
              </thead>
              <tbody>
                {respondidos.map((p) => (
                  <tr key={p.id}>
                    <td>{p.aluno}</td><td className="numero">{reais.format(p.valor_pedido)}</td><td>{t(`gestao.banco.status.${p.status}`)}</td>
                    <td className="numero">{p.valor_concedido === null ? '-' : reais.format(p.valor_concedido)}</td><td>{p.resposta ?? ''}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      )}
      {respondendo && (
        <Janela titulo={t(respondendo.aprovar ? 'banco.aprovar_titulo' : 'banco.recusar_titulo', { aluno: respondendo.aluno })}
          texto={respondendo.justificativa} acao={t(respondendo.aprovar ? 'banco.aprovar' : 'banco.recusar')} perigo={!respondendo.aprovar}
          aoConfirmar={responder(respondendo.aprovar)} aoFechar={() => setRespondendo(null)}>
          {respondendo.aprovar && (
            <Campo name="valor" type="number" min={1000} max={20000000} step={1000} defaultValue={respondendo.valor_pedido}
              rotulo={t('banco.valor')} ajuda={t('banco.valor_ajuda', { valor: reais.format(respondendo.valor_pedido) })} />
          )}
          <div className="campo">
            <label htmlFor="banco-resposta">{t('banco.mensagem')}</label>
            <textarea id="banco-resposta" name="resposta" rows={2} maxLength={300} />
          </div>
        </Janela>
      )}
    </section>
  );
}

/** Ajustes do professor no clube de um aluno: desfazer o último nível de um departamento, com devolução. */
function Ajustes({ alunoId, aoFechar }) {
  const { dados, erro, setDados } = useDados(`alunos/${alunoId}/carreira`);
  const [desfazendo, setDesfazendo] = useState(null);
  if (!dados) return erro ? <Erro>{erro}</Erro> : <p>{t('geral.carregando')}</p>;
  const desfazer = async () => {
    setDados(await api('POST', `alunos/${alunoId}/carreira/departamentos/${desfazendo.nome}/desfazer`));
    setDesfazendo(null);
  };
  return (
    <div className="ajustes-aluno">
      <h3>{t('ajustes.titulo', { aluno: dados.aluno, clube: dados.clube })}</h3>
      <p>{t('ajustes.caixa', { valor: reais.format(dados.caixa) })} {t('ajustes.texto')}</p>
      <div className="rolagem">
        <table>
          <tbody>
            {dados.departamentos.map((d) => (
              <tr key={d.nome}>
                <td>{t(`gestao.dep.${d.nome}.nome`)}</td>
                <td>{t('gestao.nivel', { nivel: d.nivel })}</td>
                <td>
                  {d.nivel > 1 ? (
                    <button type="button" className="secundario pequeno" onClick={() => setDesfazendo(d)}>
                      {t('ajustes.desfazer', { valor: reais.format(d.devolucao) })}
                    </button>
                  ) : <small>{t('ajustes.nivel_inicial')}</small>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <button type="button" className="secundario" onClick={aoFechar}>{t('geral.fechar')}</button>
      {desfazendo && (
        <Janela titulo={t('ajustes.confirmar_titulo', { departamento: t(`gestao.dep.${desfazendo.nome}.nome`) })}
          texto={t('ajustes.confirmar_texto', { nivel: desfazendo.nivel - 1, valor: reais.format(desfazendo.devolucao) })}
          acao={t('ajustes.confirmar')} aoConfirmar={desfazer} aoFechar={() => setDesfazendo(null)} />
      )}
    </div>
  );
}

export function Carreiras({ liga }) {
  const { dados, erro } = useDados(`ligas/${liga.id}/carreira`, { intervalo: 30000 });
  const [ajustando, setAjustando] = useState(null);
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
                <th className="numero">{t('missoes_prof.posicao')}</th><th className="numero">{t('missoes_prof.caixa')}</th><th>{t('missoes_prof.situacao')}</th><th />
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
                  <td><button type="button" className="secundario pequeno" onClick={() => setAjustando(u.aluno_id)}>{t('ajustes.abrir')}</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {ajustando && <Ajustes key={ajustando} alunoId={ajustando} aoFechar={() => setAjustando(null)} />}
    </section>
  );
}
