import { useState } from 'react';
import { api, BASE_API, linkColab } from '../api.js';
import { Arte } from '../arte.jsx';
import { Erro, Feito, useAcao } from '../componentes.jsx';
import { registrar } from '../estatisticas.js';
import { numero, t } from '../i18n/index.js';

function situacao(tarefa) {
  if (tarefa.concluida) return t('atividade.concluida');
  if (tarefa.tentativas === 0) return t('atividade.a_fazer');
  return tarefa.tentativas === 1 ? t('atividade.tentando_um') : t('atividade.tentando', { total: tarefa.tentativas });
}

function Icone({ nome }) {
  return <Arte caminho={`icones/${nome}.png`} largura={128} altura={128} className="icone" />;
}

const reais = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL', maximumFractionDigits: 0 });

export function Tarefas({ atividade }) {
  const { dinheiro } = atividade;
  return (
    <section className="painel">
      <h2><Icone nome="tarefa" />{t('atividade.tarefas')}</h2>
      <div className="com-personagem">
        <div>
          <p>{t('atividade.colab_texto')}</p>
          <div className="botoes">
            <a className="botao" href={linkColab(atividade.notebook)} target="_blank" rel="noreferrer">
              <Icone nome="colab" />{t('atividade.abrir_colab')}
            </a>
          </div>
        </div>
        <Arte caminho="personagens/comentarista-analise.png" largura={600} altura={600} className="espelhada" />
      </div>
      <table>
        <thead>
          <tr>
            <th>{t('atividade.tarefa')}</th><th>{t('atividade.situacao')}</th><th className="numero">{t('atividade.xp')}</th>
            {dinheiro && <th className="numero">{t('atividade.reais')}</th>}
          </tr>
        </thead>
        <tbody>
          {atividade.tarefas.map((tarefa) => (
            <tr key={tarefa.codigo}>
              <td><code>{tarefa.codigo}</code> {tarefa.codigo === 'aq' ? t('atividade.aquecimento', { titulo: tarefa.titulo }) : tarefa.titulo}</td>
              <td><span className={`etiqueta ${tarefa.concluida ? 'ativa' : tarefa.tentativas ? 'destaque' : ''}`}>{situacao(tarefa)}</span></td>
              <td className="numero">{t('atividade.de', { xp: numero(tarefa.xp), maximo: numero(tarefa.xp_maximo) })}</td>
              {dinheiro && <td className="numero">{t('atividade.de', { xp: reais.format(tarefa.reais), maximo: reais.format(tarefa.reais_maximo) })}</td>}
            </tr>
          ))}
        </tbody>
        {dinheiro && (
          <tfoot>
            <tr>
              <td colSpan={3}>{t('atividade.dinheiro_relatorio')}</td>
              <td className="numero">{t('atividade.de', { xp: reais.format(dinheiro.relatorio), maximo: reais.format(dinheiro.relatorio_maximo) })}</td>
            </tr>
            <tr>
              <td colSpan={3}>{t('atividade.dinheiro_entrega')}</td>
              <td className="numero">{dinheiro.entregue ? reais.format(dinheiro.entrega) : t('atividade.a_receber', { valor: reais.format(dinheiro.entrega) })}</td>
            </tr>
          </tfoot>
        )}
      </table>
    </section>
  );
}

function CampoDecisao({ campo, marcados, aoMudar }) {
  if (campo.maximo === 1) {
    return (
      <div className="campo">
        <label htmlFor={`decisao-${campo.id}`}>{campo.rotulo}</label>
        <select id={`decisao-${campo.id}`} required value={marcados[0] ?? ''} onChange={(e) => aoMudar([e.target.value])}>
          <option value="" disabled>{t('atividade.escolha')}</option>
          {campo.opcoes.map((o) => <option key={o.id} value={o.id}>{o.rotulo}</option>)}
        </select>
      </div>
    );
  }
  const alternar = (id) => aoMudar(marcados.includes(id) ? marcados.filter((m) => m !== id) : [...marcados, id]);
  return (
    <fieldset className="modulos opcoes-decisao">
      <legend>{campo.rotulo}</legend>
      <small role="status">{t('atividade.escolha_ate', { maximo: campo.maximo, total: marcados.length })}</small>
      {campo.opcoes.map((o) => (
        <label key={o.id}>
          <input type="checkbox" checked={marcados.includes(o.id)} onChange={() => alternar(o.id)}
            disabled={!marcados.includes(o.id) && marcados.length >= campo.maximo} />
          <span>{o.rotulo}</span>
        </label>
      ))}
    </fieldset>
  );
}

export function Decisao({ decisao, aoMudar }) {
  const [escolha, setEscolha] = useState(decisao.escolha ?? {});
  const { ocupado, erro, executar } = useAcao();
  const decidida = decisao.escolha !== null;
  const igual = decidida && decisao.campos.every((c) => [...(escolha[c.id] ?? [])].sort().join() === [...decisao.escolha[c.id]].sort().join());
  const enviar = (evento) => {
    evento.preventDefault();
    executar(async () => {
      aoMudar(await api('PUT', 'aluno/decisao', { escolha }));
      registrar('decisao_tomada');
    });
  };
  return (
    <form className="painel" onSubmit={enviar}>
      <h2><Icone nome="decisao" />{t('atividade.decisao')}</h2>
      <div className="com-personagem">
        <p>{decisao.texto}</p>
        <Arte caminho="personagens/tecnico.png" largura={800} altura={1000} />
      </div>
      {!decisao.liberada ? <p className="aviso">{t('atividade.bloqueada', { tarefas: decisao.faltam.join(', ') })}</p> : (
        <>
          <h3>{t('atividade.suas_respostas')}</h3>
          <dl className="ficha">
            {decisao.respostas.map((r) => [<dt key={r.codigo}>{r.codigo}: {r.titulo}</dt>, <dd key={`${r.codigo}-r`}>{r.resposta}</dd>])}
          </dl>
          {decisao.campos.map((c) => (
            <CampoDecisao key={c.id} campo={c} marcados={escolha[c.id] ?? []} aoMudar={(ids) => setEscolha({ ...escolha, [c.id]: ids })} />
          ))}
          <Erro>{erro}</Erro>
          {igual && <Feito>{t('atividade.decidida')}</Feito>}
          {!decidida && <p><small>{t('atividade.sem_decisao')}</small></p>}
          <button disabled={ocupado || igual}>{t(decidida ? 'atividade.mudar' : 'atividade.decidir')}</button>
        </>
      )}
    </form>
  );
}

export function Avaliacao({ relatorio }) {
  if (relatorio.nota === null) return <p><small>{t('atividade.sem_nota')}</small></p>;
  return (
    <>
      <p><b>{t('atividade.nota', { nota: relatorio.nota })}</b></p>
      {relatorio.comentario && <p className="texto-livre">{t('atividade.comentario', { texto: relatorio.comentario })}</p>}
    </>
  );
}

export function Relatorio({ relatorio, aoMudar, consulta = '' }) {
  const [texto, setTexto] = useState(relatorio?.texto ?? '');
  // Muda o endereço da imagem a cada troca, para o navegador não mostrar a anterior
  const [trocas, setTrocas] = useState(0);
  const { ocupado, erro, executar } = useAcao();
  const salvo = relatorio !== null && texto.trim() === relatorio.texto;
  const enviar = (evento) => {
    evento.preventDefault();
    executar(async () => {
      aoMudar(await api('PUT', `aluno/relatorio${consulta}`, { texto }));
      registrar('relatorio_enviado');
    });
  };
  const anexar = (evento) => {
    const [arquivo] = evento.target.files;
    evento.target.value = '';
    if (!arquivo) return;
    const corpo = new FormData();
    corpo.append('imagem', arquivo);
    executar(async () => {
      aoMudar(await api('PUT', `aluno/relatorio/imagem${consulta}`, corpo));
      setTrocas((n) => n + 1);
    });
  };
  return (
    <form className="painel" onSubmit={enviar}>
      <h2><Icone nome="relatorio" />{t('atividade.relatorio')}</h2>
      <p>{t('atividade.relatorio_texto')}</p>
      {relatorio && <Avaliacao relatorio={relatorio} />}
      {relatorio && relatorio.nota !== null && <p className="aviso">{t('atividade.reavaliar')}</p>}
      <div className="campo">
        <label htmlFor="relatorio-texto">{t('atividade.relatorio_rotulo')}</label>
        <textarea id="relatorio-texto" rows={7} required minLength={30} maxLength={1200} value={texto} onChange={(e) => setTexto(e.target.value)} />
        <small>{t('atividade.contador', { total: texto.length })}</small>
      </div>
      <div className="campo">
        <label htmlFor="relatorio-imagem">{t('atividade.imagem')}</label>
        {relatorio?.tem_imagem && (
          <img className="anexo" alt={t('atividade.imagem_alt')} src={`${BASE_API}aluno/relatorios/${relatorio.id}/imagem?v=${trocas}`} />
        )}
        <input id="relatorio-imagem" type="file" accept="image/png,image/jpeg" disabled={!relatorio || ocupado} onChange={anexar} />
        <small>{t('atividade.imagem_ajuda')}</small>
      </div>
      <Erro>{erro}</Erro>
      {salvo && <Feito>{t('atividade.relatorio_salvo')}</Feito>}
      <div className="botoes">
        <button disabled={ocupado || salvo}>{t(relatorio ? 'atividade.salvar_relatorio' : 'atividade.enviar_relatorio')}</button>
        {relatorio?.tem_imagem && (
          <button type="button" className="secundario" disabled={ocupado}
            onClick={() => executar(async () => aoMudar(await api('DELETE', `aluno/relatorio/imagem${consulta}`)))}>{t('atividade.remover_imagem')}</button>
        )}
      </div>
    </form>
  );
}

export function Historico({ rodadas }) {
  if (rodadas.length === 0) return null;
  return (
    <section className="painel">
      <h2>{t('historico.titulo')}</h2>
      {rodadas.map((r) => (
        <details key={r.numero}>
          <summary>{t('historico.resumo', { numero: r.numero, modulo: t(`modulos.${r.modulo}.titulo`) })}</summary>
          <p>{t('historico.tarefas', { feitas: r.tarefas_concluidas, total: r.tarefas, xp: numero(r.xp) })}</p>
          <p>{t(`historico.decisao.${r.decisao ?? 'nenhuma'}`)}</p>
          {r.decisao !== 'otima' && Object.entries(r.melhor_escolha).map(([campo, opcoes]) => (
            <p key={campo}>{t('historico.melhor', { campo, opcoes: opcoes.join(', ') })}</p>
          ))}
          {r.relatorio ? (
            <>
              <blockquote className="texto-livre">{r.relatorio.texto}</blockquote>
              {r.relatorio.tem_imagem && <img className="anexo" alt={t('atividade.imagem_alt')} src={`${BASE_API}aluno/relatorios/${r.relatorio.id}/imagem`} />}
              <Avaliacao relatorio={r.relatorio} />
            </>
          ) : <p>{t('historico.sem_relatorio')}</p>}
        </details>
      ))}
    </section>
  );
}
