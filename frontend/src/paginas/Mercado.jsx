import { useState } from 'react';
import { api } from '../api.js';
import { Erro, Feito, Janela, useDados } from '../componentes.jsx';
import { t } from '../i18n/index.js';
import { reais } from './Gestao.jsx';

const POSICOES = ['GOL', 'ZAG', 'LAT', 'VOL', 'MEI', 'ATA'];

function Historico({ jogador }) {
  return (
    <div className="rolagem">
      <table>
        <thead>
          <tr>
            <th>{t('mercado.temporada')}</th><th className="numero">{t('elenco.jogos')}</th><th className="numero">{t('mercado.minutos')}</th>
            <th className="numero">{t('elenco.gols')}</th><th className="numero">{t('elenco.assistencias')}</th>
            <th className="numero">{t('mercado.passes')}</th><th className="numero">{t('mercado.desarmes')}</th><th className="numero">{t('mercado.lesoes')}</th>
          </tr>
        </thead>
        <tbody>
          {jogador.historico.map((h) => (
            <tr key={h.temporada}>
              <td>{h.temporada}</td><td className="numero">{h.jogos}</td><td className="numero">{h.minutos}</td>
              <td className="numero">{h.gols}</td><td className="numero">{h.assistencias}</td>
              <td className="numero">{h.passes_certos}/{h.passes}</td><td className="numero">{h.desarmes}</td><td className="numero">{h.lesoes}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** A base de jogadores da turma: filtros, ficha com histórico e contratação. */
export default function Mercado({ versao }) {
  const [filtros, setFiltros] = useState({ posicao: '', idade_maxima: '', valor_maximo: '', nome: '', ordem: 'valor', decrescente: 'true', pagina: 1 });
  const consulta = new URLSearchParams(Object.entries(filtros).filter(([, v]) => v !== '')).toString();
  const { dados, erro } = useDados(`aluno/carreira/mercado?${consulta}`, { versao });
  const [ficha, setFicha] = useState(null);
  const [contratado, setContratado] = useState('');
  const mudar = (e) => setFiltros({ ...filtros, [e.target.name]: e.target.value, pagina: 1 });
  const contratar = async () => {
    await api('POST', `aluno/carreira/mercado/${ficha.id}`);
    setContratado(ficha.nome);
    setFicha(null);
    setFiltros({ ...filtros });
  };
  const paginas = dados ? Math.max(1, Math.ceil(dados.total / dados.por_pagina)) : 1;
  return (
    <section className="painel">
      <h2>{t('mercado.titulo')}</h2>
      <p>{t('mercado.texto')}</p>
      <p className="explica-analisado"><span className="etiqueta">{t('mercado.analisado')}</span> {t('mercado.explica_analisado', { valor: reais.format(dados?.limite_sem_analise ?? 500000) })}</p>
      {dados && <p><b>{t('mercado.caixa', { valor: reais.format(dados.caixa) })}</b></p>}
      <div className="filtros">
        <label>{t('elenco.posicao')}
          <select name="posicao" value={filtros.posicao} onChange={mudar}>
            <option value="">{t('mercado.todas')}</option>
            {POSICOES.map((p) => <option key={p} value={p}>{t(`elenco.posicoes.${p}`)}</option>)}
          </select>
        </label>
        <label>{t('mercado.idade_maxima')}<input name="idade_maxima" type="number" min="17" max="40" value={filtros.idade_maxima} onChange={mudar} /></label>
        <label>{t('mercado.valor_maximo')}<input name="valor_maximo" type="number" min="0" step="50000" value={filtros.valor_maximo} onChange={mudar} /></label>
        <label>{t('elenco.nome')}<input name="nome" value={filtros.nome} onChange={mudar} /></label>
        <label>{t('mercado.ordem')}
          <select name="ordem" value={filtros.ordem} onChange={mudar}>
            {['valor', 'reputacao', 'idade', 'nome'].map((o) => <option key={o} value={o}>{t(`mercado.ordens.${o}`)}</option>)}
          </select>
        </label>
        <label>{t('mercado.sentido')}
          <select name="decrescente" value={filtros.decrescente} onChange={mudar}>
            <option value="true">{t('mercado.decrescente')}</option>
            <option value="false">{t('mercado.crescente')}</option>
          </select>
        </label>
      </div>
      {contratado && <Feito>{t('mercado.contratado', { nome: contratado })}</Feito>}
      <Erro>{erro}</Erro>
      {dados && (
        <>
          <p><small>{t('mercado.total', { total: dados.total })}</small></p>
          <div className="rolagem">
            <table>
              <thead>
                <tr>
                  <th>{t('elenco.nome')}</th><th>{t('elenco.posicao')}</th><th className="numero">{t('elenco.idade')}</th>
                  <th className="numero">{t('mercado.reputacao')}</th><th className="numero">{t('mercado.gols_ultima')}</th>
                  <th className="numero">{t('gestao.valor')}</th><th className="numero">{t('gestao.salario')}</th>
                </tr>
              </thead>
              <tbody>
                {dados.jogadores.map((j) => (
                  <tr key={j.id} className="clicavel" onClick={() => setFicha(j)}>
                    <td>
                      <button type="button" className="link" onClick={() => setFicha(j)}>{j.nome}</button>
                      {j.analisado && <span className="etiqueta">{t('mercado.analisado')}</span>}
                    </td>
                    <td>{t(`elenco.posicoes.${j.posicao}`)}</td><td className="numero">{j.idade}</td>
                    <td className="numero">{j.reputacao.toLocaleString('pt-BR')}</td>
                    <td className="numero">{j.historico.at(-1).gols}</td>
                    <td className="numero">{reais.format(j.valor)}</td><td className="numero">{reais.format(j.salario)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="navegar-jornada">
            <button type="button" className="secundario" disabled={filtros.pagina <= 1} onClick={() => setFiltros({ ...filtros, pagina: filtros.pagina - 1 })}>&lsaquo;</button>
            <strong>{t('mercado.pagina', { pagina: filtros.pagina, total: paginas })}</strong>
            <button type="button" className="secundario" disabled={filtros.pagina >= paginas} onClick={() => setFiltros({ ...filtros, pagina: filtros.pagina + 1 })}>&rsaquo;</button>
          </div>
        </>
      )}
      {ficha && (
        <Janela larga titulo={ficha.nome} aoFechar={() => setFicha(null)}
          acao={t('mercado.contratar', { valor: reais.format(ficha.valor) })}
          aoConfirmar={ficha.valor > dados.limite_sem_analise && !ficha.analisado ? undefined : contratar}>
          <p>{t('mercado.ficha', { posicao: t(`elenco.posicoes.${ficha.posicao}`), idade: ficha.idade, altura: ficha.altura_cm, peso: ficha.peso_kg, pe: ficha.pe })}</p>
          <p>{t('mercado.preco', { valor: reais.format(ficha.valor), salario: reais.format(ficha.salario), reputacao: ficha.reputacao.toLocaleString('pt-BR') })}</p>
          <Historico jogador={ficha} />
          <p><small>{t('mercado.dica')}</small></p>
          {ficha.valor > dados.limite_sem_analise && !ficha.analisado && (
            <p className="aviso">{t('mercado.exige_analise', { valor: reais.format(dados.limite_sem_analise) })}</p>
          )}
        </Janela>
      )}
    </section>
  );
}
