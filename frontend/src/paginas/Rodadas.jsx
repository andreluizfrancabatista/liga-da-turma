import { useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api.js';
import { registrar } from '../estatisticas.js';
import { Campo, Erro, Janela, useAcao } from '../componentes.jsx';
import { data, t } from '../i18n/index.js';

function vezes(total) {
  if (total === 0) return t('rodadas.nunca');
  return total === 1 ? t('rodadas.uma_vez') : t('rodadas.vezes', { total });
}

function CampoJornadas({ valor = 1 }) {
  return <Campo name="jornadas" type="number" min={1} max={5} rotulo={t('rodadas.jornadas')} ajuda={t('rodadas.jornadas_ajuda')} defaultValue={valor} />;
}

function Abrir({ painel, aoFechar, aoAbrir }) {
  const inicial = painel.modulos.find((m) => m.sugerido) ?? painel.modulos[0];
  return (
    <Janela larga titulo={t('rodadas.abrir')} texto={t('rodadas.abrir_texto')} acao={t('rodadas.abrir')} aoFechar={aoFechar}
      aoConfirmar={({ modulo, sujeira, jornadas }) => aoAbrir({ modulo, com_sujeira: sujeira === 'on', jornadas: Number(jornadas) })}>
      <fieldset className="modulos">
        <legend>{t('rodadas.modulo')}</legend>
        {painel.modulos.map((m) => (
          <label key={m.id} className={m.disponivel ? undefined : 'indisponivel'}>
            <input type="radio" name="modulo" value={m.id} defaultChecked={m === inicial} disabled={!m.disponivel} />
            <span>
              <b>{t(`modulos.${m.id}.titulo`)}</b>
              {m.sugerido && <span className="etiqueta destaque">{t('rodadas.sugerido')}</span>}
              <small>{m.disponivel ? vezes(m.vezes) : t('rodadas.em_breve')}</small>
            </span>
          </label>
        ))}
      </fieldset>
      <label className="opcao"><input type="checkbox" name="sujeira" /> {t('rodadas.sujeira')}<small>{t('rodadas.sujeira_ajuda')}</small></label>
      <CampoJornadas />
    </Janela>
  );
}

/** Abre o telão numa aba nova, para projetar em aula. */
function Telao({ liga, principal }) {
  return (
    <Link className={principal ? 'botao' : 'botao secundario'} to={`/professor/ligas/${liga.id}/telao`} target="_blank">
      {t(principal ? 'rodadas.telao_transmitir' : 'rodadas.telao_rever')}
    </Link>
  );
}

/** Painel do professor: abrir, fechar, publicar e cancelar. `aoMudar` recebe o painel atualizado. */
export default function Rodadas({ liga, painel, aoMudar }) {
  const [janela, setJanela] = useState(null);
  const { ocupado, erro, executar } = useAcao();
  const url = `ligas/${liga.id}/rodadas`;
  const atual = painel.em_andamento;
  const fechar = () => setJanela(null);
  const mudar = async (metodo, caminho, corpo) => {
    aoMudar(await api(metodo, caminho, corpo));
    fechar();
  };
  const titulo = (r) => t('rodadas.em_andamento', { numero: r.numero, modulo: t(`modulos.${r.modulo}.titulo`) });
  return (
    <section className="painel">
      <h2>{t('rodadas.titulo')}</h2>
      {liga.status === 'preparacao' && <p>{t('rodadas.sem_ativa')}</p>}
      {liga.status === 'ativa' && !atual && (
        <div className="botoes"><button type="button" onClick={() => setJanela('abrir')}>{t('rodadas.abrir')}</button></div>
      )}
      {atual && (
        <div className="rodada-atual">
          <h3>{titulo(atual)} {atual.com_sujeira && <span className="etiqueta">{t('rodadas.com_sujeira')}</span>}</h3>
          <p>{atual.status === 'aberta' ? t('rodadas.aberta', { data: data(atual.aberta_em) }) : t('rodadas.fechada')}</p>
          {liga.status === 'ativa' && (
            <div className="botoes">
              {atual.status === 'aberta' && <button type="button" onClick={() => setJanela('fechar')}>{t('rodadas.fechar')}</button>}
              {atual.status === 'aberta' && <button type="button" className="secundario" onClick={() => setJanela('cancelar')}>{t('rodadas.cancelar')}</button>}
              {atual.status === 'fechada' && <Telao liga={liga} principal />}
              {atual.status === 'fechada' && (
                <button type="button" className="secundario" disabled={ocupado} onClick={() => executar(() => mudar('POST', `${url}/${atual.numero}/publicar`))}>{t('rodadas.publicar')}</button>
              )}
            </div>
          )}
          <Erro>{erro}</Erro>
        </div>
      )}
      {atual?.status !== 'fechada' && painel.historico.length > 0 && <div className="botoes"><Telao liga={liga} /></div>}
      {painel.historico.length > 0 && (
        <details>
          <summary>{t('rodadas.historico', { total: painel.historico.length })}</summary>
          <ul className="clubes">{painel.historico.map((r) => <li key={r.id}>{titulo(r)} <small>{data(r.publicada_em)}</small></li>)}</ul>
        </details>
      )}
      {janela === 'abrir' && <Abrir painel={painel} aoFechar={fechar} aoAbrir={async (dados) => { await mudar('POST', url, dados); registrar('rodada_aberta', { modulo: dados.modulo }); }} />}
      {janela === 'fechar' && (
        <Janela titulo={t('rodadas.fechar')} texto={t('rodadas.fechar_texto')} acao={t('rodadas.fechar')} cancelar={t('rodadas.voltar')} aoFechar={fechar}
          aoConfirmar={async ({ jornadas }) => {
            await mudar('POST', `${url}/${atual.numero}/fechar`, { jornadas: Number(jornadas) });
            registrar('rodada_fechada', { modulo: atual.modulo });
          }}>
          <CampoJornadas valor={atual.jornadas} />
        </Janela>
      )}
      {janela === 'cancelar' && (
        <Janela titulo={t('rodadas.cancelar')} texto={t('rodadas.cancelar_texto')} acao={t('rodadas.cancelar')} cancelar={t('rodadas.voltar')} perigo aoFechar={fechar}
          aoConfirmar={() => mudar('DELETE', `${url}/${atual.numero}`)} />
      )}
    </section>
  );
}
