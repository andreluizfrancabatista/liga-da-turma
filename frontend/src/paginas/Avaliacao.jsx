import { useState } from 'react';
import { api, BASE_API } from '../api.js';
import { Campo, Erro, Escudo, Feito, useAcao, useDados } from '../componentes.jsx';
import { numero, t } from '../i18n/index.js';

/** Quem já entregou o quê na rodada aberta. Atualiza sozinho. */
export function Acompanhamento({ liga, rodada }) {
  const { dados } = useDados(`ligas/${liga.id}/rodadas/${rodada.numero}/entregas`, { intervalo: 8000 });
  if (!dados) return null;
  const marca = (aluno, codigo) => {
    if (aluno.concluidas.includes(codigo)) return <span className="etiqueta ativa">{t('acompanhamento.feito')}</span>;
    if (aluno.tentadas.includes(codigo)) return <span className="etiqueta destaque">{t('acompanhamento.tentou')}</span>;
    return t('acompanhamento.nada');
  };
  return (
    <section className="painel">
      <h2>{t('acompanhamento.titulo')}</h2>
      {dados.alunos.length === 0 ? <p>{t('acompanhamento.vazio')}</p> : (
        <div className="rolagem">
          <table>
            <thead>
              <tr>
                <th>{t('acompanhamento.aluno')}</th>
                {dados.tarefas.map((c) => <th key={c}>{c}</th>)}
                <th>{t('acompanhamento.decisao')}</th><th>{t('acompanhamento.relatorio')}</th>
                <th className="numero">{t('acompanhamento.envios')}</th><th className="numero">{t('acompanhamento.dicas')}</th>
              </tr>
            </thead>
            <tbody>
              {dados.alunos.map((a) => (
                <tr key={a.aluno_id}>
                  <td>{a.nome}</td>
                  {dados.tarefas.map((c) => <td key={c}>{marca(a, c)}</td>)}
                  <td>{t(a.decidiu ? 'acompanhamento.sim' : 'acompanhamento.nada')}</td>
                  <td>{t(a.relatorio ? 'acompanhamento.sim' : 'acompanhamento.nada')}</td>
                  <td className="numero">{a.tentativas}</td><td className="numero">{a.dicas}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

function Correcao({ url, relatorio: r, aoMudar, bloqueado }) {
  const { ocupado, erro, setErro, executar } = useAcao();
  const enviar = (evento) => {
    evento.preventDefault();
    const { nota, comentario } = Object.fromEntries(new FormData(evento.currentTarget));
    if (nota === undefined) return setErro(t('relatorios.escolha'));
    executar(async () => aoMudar(await api('PUT', `${url}/${r.id}`, { nota: Number(nota), comentario })));
  };
  return (
    <article className="relatorio">
      <h3><Escudo clube={r.clube} /> {r.aluno} <small>{t('relatorios.de', { numero: r.rodada, modulo: t(`modulos.${r.modulo}.titulo`) })}</small></h3>
      <blockquote className="texto-livre">{r.texto}</blockquote>
      {r.tem_imagem && <img className="anexo" loading="lazy" alt={t('atividade.imagem_alt')} src={`${BASE_API}${url}/${r.id}/imagem`} />}
      <form onSubmit={enviar}>
        <fieldset className="rubrica" disabled={bloqueado}>
          <legend>{t('relatorios.rubrica')}</legend>
          {[0, 1, 2, 3].map((n) => (
            <label key={n}><input type="radio" name="nota" value={n} defaultChecked={r.nota === n} /> {t(`relatorios.notas.${n}`)}</label>
          ))}
        </fieldset>
        <Campo name="comentario" rotulo={t('relatorios.comentario')} defaultValue={r.comentario} maxLength={600} required={false} disabled={bloqueado} />
        <Erro>{erro}</Erro>
        {!bloqueado && <button disabled={ocupado}>{t('relatorios.salvar')}</button>}
      </form>
    </article>
  );
}

export function Relatorios({ liga }) {
  const url = `ligas/${liga.id}/relatorios`;
  const { dados, erro, setDados } = useDados(url);
  if (!dados) return erro ? <Erro>{erro}</Erro> : <p>{t('geral.carregando')}</p>;
  const pendentes = dados.filter((r) => r.nota === null);
  const corrigidos = dados.filter((r) => r.nota !== null);
  const lista = (itens) => itens.map((r) => (
    <Correcao key={`${r.id}-${r.nota}`} url={url} relatorio={r} aoMudar={setDados} bloqueado={liga.status === 'arquivada'} />
  ));
  return (
    <section className="painel">
      <h2>{t('relatorios.titulo')}</h2>
      {dados.length === 0 && <p>{t('relatorios.vazio')}</p>}
      {pendentes.length > 0 && <><h3>{t('relatorios.pendentes', { total: pendentes.length })}</h3>{lista(pendentes)}</>}
      {corrigidos.length > 0 && <details><summary>{t('relatorios.corrigidos', { total: corrigidos.length })}</summary>{lista(corrigidos)}</details>}
    </section>
  );
}

export function Xp({ liga, modulos, aoMudar }) {
  const { dados, erro } = useDados(`ligas/${liga.id}/xp`, { versao: JSON.stringify(liga.configuracoes) });
  const [porModulo, setPorModulo] = useState(false);
  const [salvo, setSalvo] = useState(false);
  const acao = useAcao();
  if (!dados) return erro ? <Erro>{erro}</Erro> : <p>{t('geral.carregando')}</p>;
  const { xp, xp_referencia: referencia } = liga.configuracoes;
  const usados = modulos.filter((m) => dados.rodadas.some((r) => r.modulo === m.id));
  const salvar = (evento) => {
    evento.preventDefault();
    const { referencia: valor, ...valores } = Object.fromEntries(new FormData(evento.currentTarget));
    setSalvo(false);
    acao.executar(async () => {
      const novos = Object.fromEntries(Object.entries(valores).map(([m, v]) => [m, Number(v)]));
      aoMudar(await api('PATCH', `ligas/${liga.id}`, { configuracoes: { xp: novos, xp_referencia: valor ? Number(valor) : null } }));
      setSalvo(true);
    });
  };
  return (
    <>
      <section className="painel">
        <div className="titulo-acao">
          <h2>{t('xp.titulo')}</h2>
          {dados.rodadas.length > 0 && <button type="button" className="secundario" onClick={() => setPorModulo(!porModulo)}>{t(porModulo ? 'xp.por_rodada' : 'xp.por_modulo')}</button>}
        </div>
        {dados.alunos.length === 0 ? <p>{t('xp.vazio')}</p> : (
          <div className="rolagem">
            <table>
              <thead>
                <tr>
                  <th>{t('xp.aluno')}</th><th>{t('xp.nivel')}</th><th className="numero">{t('xp.total')}</th>
                  {referencia && <th className="numero">{t('xp.nota')}</th>}
                  {porModulo
                    ? usados.map((m) => <th key={m.id} className="numero">{t(`modulos.${m.id}.titulo`)}</th>)
                    : dados.rodadas.map((r) => (
                      <th key={r.id} className="numero">
                        <abbr title={t('xp.rodada_longo', { numero: r.numero, modulo: t(`modulos.${r.modulo}.titulo`) })}>{t('xp.rodada', { numero: r.numero })}</abbr>
                      </th>
                    ))}
                  <th className="numero">{t('xp.pendentes')}</th>
                </tr>
              </thead>
              <tbody>
                {dados.alunos.map((a) => (
                  <tr key={a.aluno_id}>
                    <td>{a.nome}</td><td>{t(`niveis.${a.nivel}`)}</td><td className="numero"><b>{numero(a.total)}</b></td>
                    {referencia && <td className="numero">{numero(a.nota_sugerida)}</td>}
                    {porModulo
                      ? usados.map((m) => <td key={m.id} className="numero">{numero(a.por_modulo[m.id] ?? 0)}</td>)
                      : dados.rodadas.map((r) => <td key={r.id} className="numero">{numero(a.por_rodada[r.numero] ?? 0)}</td>)}
                    <td className="numero">{a.relatorios_pendentes}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
      {liga.status !== 'arquivada' && (
        <form className="painel" onSubmit={salvar}>
          <h2>{t('xp.tabela')}</h2>
          <p>{t('xp.tabela_ajuda')}</p>
          <div className="grade-xp">
            {modulos.map((m) => <Campo key={m.id} name={m.id} type="number" min={0} max={1000} rotulo={t(`modulos.${m.id}.titulo`)} defaultValue={xp[m.id]} />)}
          </div>
          <Campo name="referencia" type="number" min={1} max={100000} required={false} rotulo={t('xp.referencia')} ajuda={t('xp.referencia_ajuda')} defaultValue={referencia ?? ''} />
          <Erro>{acao.erro}</Erro>
          {salvo && <Feito>{t('geral.salvo')}</Feito>}
          <button disabled={acao.ocupado}>{t('geral.salvar')}</button>
        </form>
      )}
    </>
  );
}
