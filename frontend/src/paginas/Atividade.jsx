import { useState } from 'react';
import { api, BASE_API, linkColab } from '../api.js';
import { Arte } from '../arte.jsx';
import { Erro, Feito, Janela, useAcao } from '../componentes.jsx';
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

/** Como o dinheiro da missão é calculado, em poucas linhas. */
function ComoGanha({ dinheiro, aoFechar }) {
  return (
    <Janela titulo={t('atividade.como_ganha.titulo')} aoFechar={aoFechar}>
      <ul className="como-ganha">
        <li>{t('atividade.como_ganha.entrega', { valor: reais.format(dinheiro.entrega) })}</li>
        <li>{t('atividade.como_ganha.qualidade')}</li>
        <li>{t('atividade.como_ganha.tarefa')}</li>
        <li>{t('atividade.como_ganha.relatorio')}</li>
        <li>{t('atividade.como_ganha.atraso')}</li>
        <li>{t('atividade.como_ganha.reenvio')}</li>
      </ul>
    </Janela>
  );
}

export function Tarefas({ atividade }) {
  const { dinheiro } = atividade;
  const [explicar, setExplicar] = useState(false);
  const valor = (obtido, maximo) => (
    <button type="button" className="link" onClick={() => setExplicar(true)} title={t('atividade.como_ganha.titulo')}>
      {t('atividade.de', { xp: reais.format(obtido), maximo: reais.format(maximo) })}
    </button>
  );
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
              <td><code>{tarefa.codigo}</code> {tarefa.titulo}</td>
              <td><span className={`etiqueta ${tarefa.concluida ? 'ativa' : tarefa.tentativas ? 'destaque' : ''}`}>{situacao(tarefa)}</span></td>
              <td className="numero">{t('atividade.de', { xp: numero(tarefa.xp), maximo: numero(tarefa.xp_maximo) })}</td>
              {dinheiro && <td className="numero">{valor(tarefa.reais, tarefa.reais_maximo)}</td>}
            </tr>
          ))}
        </tbody>
        {dinheiro && (
          <tfoot>
            <tr>
              <td colSpan={3}>{t('atividade.dinheiro_relatorio')}</td>
              <td className="numero">{valor(dinheiro.relatorio, dinheiro.relatorio_maximo)}</td>
            </tr>
            <tr>
              <td colSpan={3}>{t('atividade.dinheiro_entrega')}</td>
              <td className="numero">{dinheiro.entregue ? reais.format(dinheiro.entrega) : t('atividade.a_receber', { valor: reais.format(dinheiro.entrega) })}</td>
            </tr>
          </tfoot>
        )}
      </table>
      {dinheiro && <p><button type="button" className="link" onClick={() => setExplicar(true)}>{t('atividade.como_ganha.abrir')}</button></p>}
      {explicar && <ComoGanha dinheiro={dinheiro} aoFechar={() => setExplicar(false)} />}
    </section>
  );
}

function Avaliacao({ relatorio }) {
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
        <small className="aviso-conduta">{t('atividade.imagem_conduta')}</small>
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
