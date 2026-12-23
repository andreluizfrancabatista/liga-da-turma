import { useState } from 'react';
import { api, linkColab } from '../api.js';
import { Erro, Janela, useAcao, useDados } from '../componentes.jsx';
import { data, t } from '../i18n/index.js';

export const reais = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL', maximumFractionDigits: 0 });

function Departamentos({ lista, caixa, aoMudar }) {
  const { ocupado, erro, executar } = useAcao();
  const melhorar = (nome) => executar(async () => aoMudar(await api('POST', `aluno/carreira/departamentos/${nome}`)));
  return (
    <section className="painel">
      <h2>{t('gestao.departamentos')}</h2>
      <div className="departamentos">
        {lista.map((d) => (
          <div key={d.nome} className="departamento">
            <h3>{t(`gestao.dep.${d.nome}.nome`)}</h3>
            <div className="nivel" aria-label={t('gestao.nivel', { nivel: d.nivel })}>
              {[1, 2, 3, 4, 5].map((n) => <span key={n} className={n <= d.nivel ? 'cheio' : undefined} />)}
            </div>
            <p>{t(`gestao.dep.${d.nome}.efeito`)}</p>
            {d.custo_proximo ? (
              <button type="button" className="secundario" disabled={ocupado || caixa < d.custo_proximo} onClick={() => melhorar(d.nome)}>
                {t('gestao.melhorar', { valor: reais.format(d.custo_proximo) })}
              </button>
            ) : <small>{t('gestao.maximo')}</small>}
          </div>
        ))}
      </div>
      <Erro>{erro}</Erro>
    </section>
  );
}

function Elenco({ elenco, aoMudar }) {
  const [vendendo, setVendendo] = useState(null);
  const vender = async () => {
    aoMudar(await api('POST', `aluno/carreira/elenco/${vendendo.id}/vender`));
    setVendendo(null);
  };
  const folha = elenco.reduce((s, j) => s + j.salario, 0);
  return (
    <section className="painel">
      <h2>{t('gestao.elenco', { total: elenco.length })}</h2>
      <p>{t('gestao.folha', { valor: reais.format(folha) })}</p>
      <div className="rolagem">
        <table>
          <thead>
            <tr>
              <th className="numero">{t('elenco.numero')}</th><th>{t('elenco.nome')}</th><th>{t('elenco.posicao')}</th>
              <th className="numero">{t('elenco.idade')}</th><th>{t('gestao.origem')}</th>
              <th className="numero">{t('gestao.valor')}</th><th className="numero">{t('gestao.salario')}</th><th>{t('elenco.situacao')}</th><th />
            </tr>
          </thead>
          <tbody>
            {elenco.map((j) => (
              <tr key={j.id}>
                <td className="numero">{j.numero}</td><td>{j.nome}</td><td>{t(`elenco.posicoes.${j.posicao}`)}</td>
                <td className="numero">{j.idade}</td><td>{t(`gestao.origens.${j.origem}`)}</td>
                <td className="numero">{reais.format(j.valor)}</td><td className="numero">{reais.format(j.salario)}</td>
                <td className={j.fora_por ? 'lesionado' : undefined}>{j.fora_por ? t('gestao.lesionado', { rodadas: j.fora_por }) : t('elenco.apto')}</td>
                <td><button type="button" className="secundario pequeno" onClick={() => setVendendo(j)}>{t('gestao.vender')}</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {vendendo && (
        <Janela titulo={t('gestao.vender_titulo', { nome: vendendo.nome })}
          texto={t('gestao.vender_texto', { valor: reais.format(Math.round(vendendo.valor * 0.5 / 1000) * 1000) })}
          acao={t('gestao.vender')} perigo aoConfirmar={vender} aoFechar={() => setVendendo(null)} />
      )}
    </section>
  );
}

function Scouting({ relatorios, sequencia }) {
  return (
    <section className="painel">
      <h2>{t('gestao.scouting.titulo')}</h2>
      <p>{t('gestao.scouting.texto')}</p>
      <p><b>{t('gestao.scouting.sequencia', { total: sequencia })}</b></p>
      <div className="botoes">
        <a className="botao" href={linkColab('14-scouting.ipynb')} target="_blank" rel="noreferrer">{t('gestao.scouting.abrir')}</a>
      </div>
      {relatorios.length === 0 ? <p>{t('gestao.scouting.nenhum')}</p> : (
        <ul className="relatorios-scouting">
          {relatorios.map((r) => (
            <li key={r.id}>
              <small>{data(r.enviado_em)}</small>
              <p>{r.texto}</p>
              <p>{r.alvos.map((a) => `${a.nome} (${t(`elenco.posicoes.${a.posicao}`)})`).join(', ')}</p>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function Extrato({ linhas }) {
  return (
    <section className="painel">
      <h2>{t('gestao.extrato')}</h2>
      <div className="rolagem">
        <table>
          <tbody>
            {linhas.map((l, i) => (
              <tr key={i}>
                <td>{data(l.criado_em)}</td><td>{l.descricao}</td>
                <td className={`numero ${l.valor < 0 ? 'negativo' : 'positivo'}`}>{reais.format(l.valor)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

/** Caixa, departamentos, elenco com contratos e extrato do clube no modo carreira. */
export default function Gestao({ versao }) {
  const { dados, erro, setDados } = useDados('aluno/carreira/clube', { versao });
  if (!dados) return erro ? <Erro>{erro}</Erro> : <p>{t('geral.carregando')}</p>;
  return (
    <>
      <section className="painel caixa-clube">
        <h2>{t('gestao.caixa')}</h2>
        <b className={dados.caixa < 0 ? 'negativo' : undefined}>{reais.format(dados.caixa)}</b>
        <p>{t('gestao.como_ganhar')}</p>
      </section>
      <Departamentos lista={dados.departamentos} caixa={dados.caixa} aoMudar={setDados} />
      <Elenco elenco={dados.elenco} aoMudar={setDados} />
      <Scouting relatorios={dados.scouting} sequencia={dados.sequencia_scouting} />
      <Extrato linhas={dados.extrato} />
    </>
  );
}
