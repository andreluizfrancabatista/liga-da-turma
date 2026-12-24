import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { api, BASE_API } from '../api.js';
import { Abas, Campo, Copiar, Erro, Escudo, Feito, Janela, Pagina, useAcao, useDados } from '../componentes.jsx';
import { data, t } from '../i18n/index.js';
import { Acompanhamento, Relatorios, Xp } from './Avaliacao.jsx';
import Campeonato from './Campeonato.jsx';
import { CamposConfiguracao, lerConfiguracao } from './Ligas.jsx';
import { Carreiras, Emprestimos, PainelMissoes } from './MissoesProfessor.jsx';
import Rodadas from './Rodadas.jsx';
import { SupercopaDoProfessor } from './Supercopa.jsx';

function Configuracoes({ liga, aoMudar }) {
  const { ocupado, erro, executar } = useAcao();
  const [salvo, setSalvo] = useState(false);
  const preparando = liga.status === 'preparacao';
  const carreira = liga.configuracoes?.modo === 'carreira';
  const editavel = carreira ? ['preparacao', 'ativa'].includes(liga.status) : preparando;
  const enviar = (evento) => {
    evento.preventDefault();
    const { nome, ...campos } = Object.fromEntries(new FormData(evento.currentTarget));
    setSalvo(false);
    executar(async () => {
      aoMudar(await api('PATCH', `ligas/${liga.id}`, { nome, ...(editavel && { configuracoes: lerConfiguracao(campos) }) }));
      setSalvo(true);
    });
  };
  return (
    <form className="painel" onSubmit={enviar}>
        <h2>{t('liga.configuracoes')}</h2>
        <Campo name="nome" rotulo={t('ligas.nome')} defaultValue={liga.nome} minLength={3} maxLength={100} />
        {editavel && <CamposConfiguracao valores={liga.configuracoes} carreira={carreira} />}
        <Erro>{erro}</Erro>
        {salvo && <Feito>{t('geral.salvo')}</Feito>}
        <button disabled={ocupado}>{t('geral.salvar')}</button>
    </form>
  );
}

function Alunos({ liga, abrir }) {
  const arquivada = liga.status === 'arquivada';
  if (!liga.alunos.length) return <p>{t('alunos.vazio', { codigo: liga.codigo })}</p>;
  return (
    <div className="rolagem">
      <table>
        <thead>
          <tr><th>{t('alunos.nome')}</th><th>{t('alunos.clube')}</th><th>{t('alunos.acesso')}</th><th>{t('alunos.acoes')}</th></tr>
        </thead>
        <tbody>
          {liga.alunos.map((a) => (
            <tr key={a.id}>
              <td>{a.nome}</td>
              <td><Escudo clube={a.clube} /> {a.clube.nome}</td>
              <td>{data(a.ultimo_acesso_em)}</td>
              <td className="acoes">
                {!arquivada && <button type="button" className="texto" onClick={() => abrir('editar', a)}>{t('alunos.editar')}</button>}
                {!arquivada && <button type="button" className="texto" onClick={() => abrir('pin', a)}>{t('alunos.pin')}</button>}
                <button type="button" className="texto vermelho" onClick={() => abrir('remover', a)}>{t('alunos.remover')}</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const ABAS = ['rodada', 'campeonato', 'relatorios', 'xp', 'alunos', 'configuracoes'];
const ABAS_CARREIRA = ['missoes', 'carreiras', 'relatorios', 'alunos', 'configuracoes'];

export default function Liga() {
  const { id } = useParams();
  const navegar = useNavigate();
  const [liga, setLiga] = useState(null);
  const [janela, setJanela] = useState(null);
  const [aba, setAba] = useState('rodada');
  const { erro, setErro } = useAcao();
  const { dados: painel, setDados: setPainel } = useDados(`ligas/${id}/rodadas`, { versao: liga?.status });
  useEffect(() => {
    setLiga(null);
    api('GET', `ligas/${id}`).then(setLiga, (e) =>
      e.codigo === 'nao_autenticado' ? navegar('/professor/login', { replace: true }) : setErro(e.message));
  }, [id, navegar, setErro]);
  const sair = async () => {
    await api('POST', 'professor/logout').catch(() => {});
    navegar('/');
  };
  if (!liga) return <Pagina fundo="estudio">{erro ? <Erro>{erro}</Erro> : <p>{t('geral.carregando')}</p>}</Pagina>;

  const fechar = () => setJanela(null);
  const abrir = (tipo, aluno) => setJanela({ tipo, aluno });
  const mudar = (metodo, caminho, corpo) => async () => {
    setLiga(await api(metodo, caminho, corpo));
    fechar();
  };
  const url = `ligas/${liga.id}`;
  const { tipo, aluno } = janela ?? {};
  const csv = <a href={`${BASE_API}${url}/exportar.csv`} download>{t('liga.exporte_antes')}</a>;
  const digitar = <Campo name="confirmacao" rotulo={t('liga.digite_nome', { nome: liga.nome })} autoComplete="off" />;
  const simples = (nome, perigo = false, texto = t(`liga.${nome}_confirma`)) => (
    <Janela titulo={t(`liga.${nome}`)} texto={texto} acao={t(`liga.${nome}`)} perigo={perigo}
      aoConfirmar={mudar('POST', `${url}/${nome}`)} aoFechar={fechar} />
  );
  const janelas = {
    ativar: () => simples('ativar', false, t(liga.configuracoes?.modo === 'carreira' ? 'liga.ativar_confirma_carreira' : 'liga.ativar_confirma')),
    encerrar: () => simples('encerrar'),
    arquivar: () => simples('arquivar'),
    codigo: () => (
      <Janela titulo={t('liga.codigo_trocar')} texto={t('liga.codigo_confirma')} acao={t('liga.codigo_trocar')}
        aoConfirmar={mudar('POST', `${url}/codigo`)} aoFechar={fechar} />
    ),
    duplicar: () => (
      <Janela titulo={t('liga.duplicar')} texto={t('liga.duplicar_texto')} acao={t('ligas.criar')} aoFechar={fechar}
        aoConfirmar={async ({ nome }) => {
          const nova = await api('POST', `${url}/duplicar`, { nome });
          fechar();
          navegar(`/professor/ligas/${nova.id}`);
        }}>
        <Campo name="nome" rotulo={t('liga.duplicar_nome')} minLength={3} maxLength={100} autoFocus />
      </Janela>
    ),
    resetar: () => (
      <Janela titulo={t('liga.resetar')} texto={t('liga.resetar_texto')} acao={t('liga.resetar')} perigo aoFechar={fechar}
        aoConfirmar={({ confirmacao, manter }) => mudar('POST', `${url}/resetar`, { confirmacao, manter_alunos: manter === 'on' })()}>
        <p>{csv}</p>
        <label className="opcao"><input type="checkbox" name="manter" defaultChecked /> {t('liga.resetar_manter')}</label>
        {digitar}
      </Janela>
    ),
    excluir: () => (
      <Janela titulo={t('liga.excluir')} texto={t('liga.excluir_texto')} acao={t('liga.excluir')} perigo aoFechar={fechar}
        aoConfirmar={async ({ confirmacao }) => {
          await api('DELETE', url, { confirmacao });
          navegar('/professor');
        }}>
        <p>{csv}</p>
        {digitar}
      </Janela>
    ),
    editar: () => (
      <Janela titulo={t('alunos.editar')} acao={t('geral.salvar')} aoFechar={fechar}
        aoConfirmar={({ nome, nome_clube }) =>
          mudar('PATCH', `alunos/${aluno.id}`, { nome, ...(nome_clube !== aluno.clube.nome && { nome_clube }) })()}>
        <Campo name="nome" rotulo={t('alunos.nome')} defaultValue={aluno.nome} maxLength={100} />
        <Campo name="nome_clube" rotulo={t('alunos.clube')} ajuda={t('aluno.identidade.aviso')} defaultValue={aluno.clube.nome} maxLength={30} />
      </Janela>
    ),
    pin: () => (
      <Janela titulo={t('alunos.pin')} texto={t('alunos.pin_confirma', { nome: aluno.nome })} acao={t('alunos.pin')} aoFechar={fechar}
        aoConfirmar={async () => {
          const { pin } = await api('POST', `alunos/${aluno.id}/pin`);
          setJanela({ tipo: 'pin_novo', aluno, pin });
        }} />
    ),
    pin_novo: () => (
      <Janela key="pin_novo" titulo={t('alunos.pin_feito', { nome: aluno.nome })} texto={t('alunos.pin_anote')} aoFechar={fechar}>
        <p className="codigo-grande">{janela.pin}</p>
      </Janela>
    ),
    remover: () => (
      <Janela titulo={t('alunos.remover')} texto={t('alunos.remover_confirma', { nome: aluno.nome, clube: aluno.clube.nome })}
        acao={t('alunos.remover')} perigo aoConfirmar={mudar('DELETE', `alunos/${aluno.id}`)} aoFechar={fechar} />
    ),
  };
  const aberta = ['preparacao', 'ativa'].includes(liga.status);
  const abas = liga.configuracoes?.modo === 'carreira' ? ABAS_CARREIRA : ABAS;
  const abaAtual = abas.includes(aba) ? aba : abas[0];
  const arquivada = liga.status === 'arquivada';

  return (
    <Pagina fundo="estudio" contexto={t('login_professor.titulo')} aoSair={sair}>
      <p><Link to="/professor">{t('liga.voltar')}</Link></p>
      <div className="titulo-acao">
        <h1>{liga.nome}</h1>
        <span className={`etiqueta ${liga.status}`}>{t(`status.${liga.status}`)}</span>
      </div>
      {aberta && (
        <section className="painel codigo-liga">
          <div>
            <h2>{t('liga.codigo')}</h2>
            <p className="codigo-grande">{liga.codigo}</p>
          </div>
          <div className="botoes">
            <Copiar texto={liga.codigo} />
            <button type="button" className="secundario" onClick={() => abrir('codigo')}>{t('liga.codigo_trocar')}</button>
            {liga.status === 'preparacao' && <button type="button" onClick={() => abrir('ativar')}>{t('liga.ativar')}</button>}
            {liga.status === 'ativa' && <button type="button" onClick={() => abrir('encerrar')}>{t('liga.encerrar')}</button>}
          </div>
        </section>
      )}
      <Abas opcoes={abas} atual={abaAtual} aoMudar={setAba} prefixo="liga.abas" />
      {abaAtual === 'missoes' && <PainelMissoes liga={liga} />}
      {abaAtual === 'carreiras' && <><Emprestimos liga={liga} /><Carreiras liga={liga} /><SupercopaDoProfessor liga={liga} /></>}
      {abaAtual === 'rodada' && painel && (
        <>
          <Rodadas liga={liga} painel={painel} aoMudar={setPainel} />
          {painel.em_andamento && <Acompanhamento key={painel.em_andamento.id} liga={liga} rodada={painel.em_andamento} />}
        </>
      )}
      {abaAtual === 'campeonato' && painel && (
        <Campeonato base={url} versao={`${painel.em_andamento?.id}-${painel.em_andamento?.status}-${painel.historico.length}`} />
      )}
      {abaAtual === 'relatorios' && <Relatorios liga={liga} />}
      {abaAtual === 'xp' && painel && <Xp liga={liga} modulos={painel.modulos} aoMudar={setLiga} />}
      {abaAtual === 'alunos' && (
          <section className="painel">
            <h2>{t('alunos.titulo', { total: liga.total_alunos })}</h2>
            <Alunos liga={liga} abrir={abrir} />
            <details>
              <summary>{t('alunos.bots', { total: liga.bots.length })}</summary>
              <ul className="clubes">{liga.bots.map((c) => <li key={c.id}><Escudo clube={c} /> {c.nome}</li>)}</ul>
            </details>
          </section>
      )}
      {abaAtual === 'configuracoes' && (
        <>
          {!arquivada && <Configuracoes key={`${liga.id}-${liga.status}`} liga={liga} aoMudar={setLiga} />}
          <section className="painel">
            <h2>{t('liga.outras')}</h2>
            <div className="botoes">
              <a className="botao secundario" href={`${BASE_API}${url}/exportar.csv`} download>{t('liga.exportar')}</a>
              <button type="button" className="secundario" onClick={() => abrir('duplicar')}>{t('liga.duplicar')}</button>
              {arquivada
                ? <button type="button" className="secundario" onClick={() => mudar('POST', `${url}/desarquivar`)().catch((e) => setErro(e.message))}>{t('liga.desarquivar')}</button>
                : <button type="button" className="secundario" onClick={() => abrir('arquivar')}>{t('liga.arquivar')}</button>}
            </div>
            <Erro>{erro}</Erro>
            <h2>{t('liga.perigo')}</h2>
            <div className="botoes">
              {!arquivada && <button type="button" className="perigo" onClick={() => abrir('resetar')}>{t('liga.resetar')}</button>}
              <button type="button" className="perigo" onClick={() => abrir('excluir')}>{t('liga.excluir')}</button>
            </div>
          </section>
        </>
      )}
      {tipo && janelas[tipo]()}
    </Pagina>
  );
}
