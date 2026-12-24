import { api, BASE_API } from '../api.js';
import { Campo, Erro, Escudo, useAcao, useDados } from '../componentes.jsx';
import { t } from '../i18n/index.js';

/** Correção dos relatórios das missões: pendentes primeiro. */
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
