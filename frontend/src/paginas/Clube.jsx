import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api, BASE_API } from '../api.js';
import { Arte } from '../arte.jsx';
import { Abas, Campo, CampoPin, Copiar, Erro, Escudo, Feito, Janela, Pagina, useAcao, useDados } from '../componentes.jsx';
import EditorEscudo from '../escudo/Editor.jsx';
import { numero, t } from '../i18n/index.js';
import { Letreiro, Vinheta } from '../transmissao.jsx';
import { Decisao, Historico, Relatorio, Tarefas } from './Atividade.jsx';
import Campeonato from './Campeonato.jsx';
import Carreira from './Carreira.jsx';
import Gestao from './Gestao.jsx';
import Mercado from './Mercado.jsx';
import Missoes from './Missoes.jsx';
import Elenco from './Elenco.jsx';

function Identidade({ clube, aoSalvar }) {
  const { ocupado, erro, executar } = useAcao();
  const [salvo, setSalvo] = useState(false);
  const [rascunho, setRascunho] = useState({ nome: clube.nome, cor_primaria: clube.cor_primaria, cor_secundaria: clube.cor_secundaria });
  const [escudo, setEscudo] = useState(clube.escudo);
  const mudar = (evento) => {
    setSalvo(false);
    setRascunho({ ...rascunho, [evento.target.name]: evento.target.value });
  };
  const enviar = (evento) => {
    evento.preventDefault();
    setSalvo(false);
    executar(async () => {
      aoSalvar(await api('PUT', 'aluno/clube', { ...rascunho, escudo }));
      setSalvo(true);
    });
  };
  return (
    <form className="painel" onSubmit={enviar}>
      <h2>{t('aluno.identidade.titulo')}</h2>
      <Campo name="nome" rotulo={t('entrar.clube')} ajuda={t('aluno.identidade.aviso')} value={rascunho.nome} onChange={mudar} minLength={3} maxLength={30} />
      <div className="cores">
        <Campo name="cor_primaria" type="color" rotulo={t('aluno.identidade.cor_primaria')} value={rascunho.cor_primaria} onChange={mudar} />
        <Campo name="cor_secundaria" type="color" rotulo={t('aluno.identidade.cor_secundaria')} value={rascunho.cor_secundaria} onChange={mudar} />
      </div>
      <EditorEscudo clube={{ ...clube, ...rascunho }} escudo={escudo} aoMudar={(novo) => { setSalvo(false); setEscudo(novo); }} />
      <Erro>{erro}</Erro>
      {salvo && <Feito>{t('geral.salvo')}</Feito>}
      <button disabled={ocupado}>{t('geral.salvar')}</button>
    </form>
  );
}

function Token() {
  const { ocupado, erro, executar } = useAcao();
  const [token, setToken] = useState('');
  const [confirmando, setConfirmando] = useState(false);
  const [renovado, setRenovado] = useState(false);
  const mostrar = () => executar(async () => setToken((await api('GET', 'aluno/token')).token));
  const renovar = async () => {
    setToken((await api('POST', 'aluno/token')).token);
    setRenovado(true);
    setConfirmando(false);
  };
  return (
    <section className="painel">
      <h2>{t('aluno.token.titulo')}</h2>
      <p>{t('aluno.token.texto')}</p>
      {token && <code className="token">{token}</code>}
      <Erro>{erro}</Erro>
      {renovado && <Feito>{t('aluno.token.novo_feito')}</Feito>}
      <div className="botoes">
        {token ? <Copiar texto={token} /> : <button type="button" disabled={ocupado} onClick={mostrar}>{t('aluno.token.mostrar')}</button>}
        <button type="button" className="secundario" onClick={() => setConfirmando(true)}>{t('aluno.token.novo')}</button>
      </div>
      {confirmando && (
        <Janela titulo={t('aluno.token.novo')} texto={t('aluno.token.novo_confirma')} acao={t('aluno.token.novo')}
          aoConfirmar={renovar} aoFechar={() => setConfirmando(false)} />
      )}
    </section>
  );
}

function TrocarPin() {
  const { ocupado, erro, setErro, executar } = useAcao();
  const [feito, setFeito] = useState(false);
  const enviar = (evento) => {
    evento.preventDefault();
    const formulario = evento.currentTarget;
    const { pin2, ...dados } = Object.fromEntries(new FormData(formulario));
    setFeito(false);
    if (dados.pin_novo !== pin2) return setErro(t('entrar.pin_diferente'));
    executar(async () => {
      await api('PUT', 'aluno/pin', dados);
      formulario.reset();
      setFeito(true);
    });
  };
  return (
    <details className="painel">
      <summary>{t('aluno.pin.titulo')}</summary>
      <form onSubmit={enviar}>
        <CampoPin name="pin_atual" rotulo={t('aluno.pin.atual')} autoComplete="current-password" />
        <CampoPin name="pin_novo" rotulo={t('aluno.pin.novo')} autoComplete="new-password" />
        <CampoPin name="pin2" rotulo={t('entrar.pin_repetir')} autoComplete="new-password" />
        <Erro>{erro}</Erro>
        {feito && <Feito>{t('aluno.pin.feito')}</Feito>}
        <button disabled={ocupado}>{t('aluno.pin.titulo')}</button>
      </form>
    </details>
  );
}

function Rodada({ atual, liga, clube }) {
  const { rodada, jogos } = atual;
  return (
    <section className="painel">
      {rodada ? (
        <>
          <h2>{t('aluno.rodada.titulo', { numero: rodada.numero })}</h2>
          <p>{t(`aluno.rodada.${rodada.status}`)}</p>
          <dl className="ficha">
            <dt>{t('aluno.rodada.modulo')}</dt><dd>{t(`modulos.${rodada.modulo}.titulo`)}</dd>
            <dt>{t('aluno.rodada.decisao')}</dt><dd>{t(`modulos.${rodada.modulo}.decisao`)}</dd>
            <dt>{t('aluno.rodada.vale')}</dt><dd>{rodada.valor_xp}</dd>
          </dl>
          {rodada.com_sujeira && <p>{t('aluno.rodada.sujeira')}</p>}
        </>
      ) : liga.status === 'ativa' && <p>{t('aluno.rodada.nenhuma')}</p>}
      {jogos.length > 0 && (
        <>
          <h3>{t(jogos.length > 1 ? 'aluno.rodada.proximos' : 'aluno.rodada.proximo')}</h3>
          {jogos.map((j) => {
            const [casa, fora] = j.mando ? [clube, j.adversario] : [j.adversario, clube];
            return (
              <div key={j.jornada}>
                <div className="placar-proximo">
                  <span className="lado">{casa.nome} <Escudo clube={casa} tamanho="medio" /></span>
                  <span className="x">x</span>
                  <span className="lado"><Escudo clube={fora} tamanho="medio" /> {fora.nome}</span>
                </div>
                <small>{t('aluno.rodada.jornada', { numero: j.jornada })}, {t(j.mando ? 'aluno.rodada.em_casa' : 'aluno.rodada.fora')}</small>
              </div>
            );
          })}
        </>
      )}
    </section>
  );
}

/** Tarefas, decisão e relatório da rodada aberta. `versao` muda quando chega algo pelo Colab. */
function Atividade({ versao }) {
  const { dados, erro, setDados } = useDados('aluno/atividade', { versao });
  if (!dados) return erro ? <p className="aviso">{erro}</p> : <p>{t('geral.carregando')}</p>;
  return (
    <>
      <Token />
      <Tarefas atividade={dados} />
      {/* As chaves recarregam o formulário quando a decisão é liberada ou o relatório aparece por outra aba */}
      <Decisao key={`d-${dados.decisao.liberada}`} decisao={dados.decisao} aoMudar={setDados} />
      <Relatorio key={`r-${dados.relatorio?.id}`} relatorio={dados.relatorio} aoMudar={setDados} />
    </>
  );
}

/** Os emblemas de todos os níveis e o XP que cada um pede. */
function Niveis({ progresso: p, aoFechar }) {
  return (
    <Janela titulo={t('niveis_janela.titulo')} texto={t('niveis_janela.texto', { xp: numero(p.xp) })} aoFechar={aoFechar}>
      <ul className="lista-niveis">
        {p.niveis.map((n) => (
          <li key={n.id} className={n.id === p.nivel.id ? 'atual' : p.xp >= n.a_partir ? 'alcancado' : undefined}>
            <Arte caminho={`niveis/${n.id}.png`} largura={256} altura={256} alt="" />
            <span><b>{t(`niveis.${n.id}`)}</b><small>{t('niveis_janela.a_partir', { xp: numero(n.a_partir) })}</small></span>
            {n.id === p.nivel.id && <em>{t('niveis_janela.voce')}</em>}
          </li>
        ))}
      </ul>
    </Janela>
  );
}

function Nivel({ progresso: p }) {
  const [aberto, setAberto] = useState(false);
  const parte = p.proximo_nivel ? (p.xp - p.nivel.a_partir) / (p.proximo_nivel.a_partir - p.nivel.a_partir) : 1;
  return (
    <div className="nivel">
      <Arte caminho={`niveis/${p.nivel.id}.png`} largura={256} altura={256} alt={t(`niveis.${p.nivel.id}`)} />
      <div>
        <b>{t('aluno.xp', { xp: numero(p.xp), nivel: t(`niveis.${p.nivel.id}`) })}</b>
        <div className="barra-xp" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(100 * parte)}
          aria-label={t('aluno.progresso_nivel')}><span style={{ width: `${Math.min(100, 100 * parte)}%` }} /></div>
        <button type="button" className="link-niveis" onClick={() => setAberto(true)}>
          {p.proximo_nivel
            ? t('aluno.proximo_nivel', { falta: numero(p.proximo_nivel.a_partir - p.xp), nivel: t(`niveis.${p.proximo_nivel.id}`) })
            : t('niveis_janela.ver')}
        </button>
      </div>
      {aberto && <Niveis progresso={p} aoFechar={() => setAberto(false)} />}
    </div>
  );
}

/** Liga encerrada: o campeão e a posição final do clube, com o troféu. */
function FimDaLiga({ versao, meuClube }) {
  const { dados } = useDados('aluno/campeonato', { versao });
  if (!dados?.tabela.length) return null;
  const [campeao] = dados.tabela;
  const meu = dados.tabela.find((l) => l.clube.id === meuClube);
  return (
    <section className="painel">
      <h2>{t('aluno.fim.titulo')}</h2>
      <div className="com-personagem">
        <div>
          <p className="placar-campeao"><Escudo clube={campeao.clube} tamanho="grande" /> <b>{campeao.clube.nome}</b></p>
          <p>{t('aluno.fim.campeao', { pontos: campeao.pontos })}</p>
          {meu && meu !== campeao && <p>{t('aluno.fim.posicao', { posicao: meu.posicao, pontos: meu.pontos })}</p>}
          {meu === campeao && <p><b>{t('aluno.fim.voce_campeao')}</b></p>}
        </div>
        <Arte caminho="trofeu.png" largura={800} altura={1000} />
      </div>
    </section>
  );
}

const ABAS = ['rodada', 'campeonato', 'elenco', 'clube'];
const ABAS_CARREIRA = ['carreira', 'missoes', 'gestao', 'mercado', 'clube'];

export default function Clube() {
  const navegar = useNavigate();
  const deslogar = () => navegar('/voltar', { replace: true });
  // Consulta leve e frequente. Quando a situação muda, os dados maiores são buscados de novo.
  const { dados: atual } = useDados('aluno/rodada', { intervalo: 5000, aoDeslogar: deslogar });
  const versao = atual ? `${atual.jornadas_publicadas}-${atual.rodada?.id}-${atual.rodada?.status}-${atual.jogos[0]?.jornada}` : '';
  const { dados: estado, erro, setDados: setEstado } = useDados('aluno/estado', { aoDeslogar: deslogar, versao });
  const { dados: progresso } = useDados('aluno/progresso', { versao: `${versao}-${atual?.versao}` });
  const [aba, setAba] = useState(null);
  const carreiraAtiva = estado?.liga.modo === 'carreira';
  const { dados: novidades, setDados: setNovidades } = useDados(carreiraAtiva ? 'aluno/carreira/novidades' : null, { intervalo: 15000 });
  const abaVista = aba ?? (carreiraAtiva ? ABAS_CARREIRA[0] : null);
  // Aba aberta com novidade: marca como vista (a marca some)
  useEffect(() => {
    if (carreiraAtiva && novidades?.novas[abaVista]) {
      api('POST', `aluno/carreira/novidades/${abaVista}`).then(setNovidades, () => {});
    }
  }, [carreiraAtiva, abaVista, novidades, setNovidades]);
  const sair = async () => {
    await api('POST', 'aluno/logout').catch(() => {});
    navegar('/');
  };
  if (!estado || !atual) return <Pagina fundo="sala-de-analise">{erro ? <Erro>{erro}</Erro> : <p>{t('geral.carregando')}</p>}</Pagina>;
  const { clube, liga } = estado;
  const carreira = liga.modo === 'carreira';
  const abas = carreira ? ABAS_CARREIRA : ABAS;
  const abaAtual = aba ?? abas[0];
  return (
    <Pagina contexto={liga.nome} aoSair={sair} fundo="sala-de-analise">
      {!carreira && liga.status === 'ativa' && atual.rodada?.status === 'aberta' && <Vinheta rodada={atual.rodada} />}
      <div className="cabecalho-clube">
        <Escudo clube={clube} tamanho="grande" />
        <div>
          <h1>{clube.nome}</h1>
          <p>{t('aluno.ola', { nome: estado.nome })}</p>
          {progresso && <Nivel progresso={progresso} />}
        </div>
      </div>
      <Abas opcoes={abas} atual={abaAtual} aoMudar={setAba} prefixo="aluno.abas" marcas={carreira ? novidades?.novas : undefined} />
      {abaAtual === 'rodada' && (
        <>
          {liga.status !== 'ativa' && <p className="aviso">{t(`aluno.status.${liga.status}`)}</p>}
          {liga.status === 'encerrada' && <FimDaLiga versao={versao} meuClube={clube.id} />}
          {liga.status === 'ativa' && <Rodada atual={atual} liga={liga} clube={clube} />}
          {liga.status === 'ativa' && atual.rodada?.status === 'aberta' && <Atividade key={atual.rodada.id} versao={atual.versao} />}
          {progresso && <Historico rodadas={progresso.rodadas} />}
        </>
      )}
      {abaAtual === 'carreira' && <Carreira versao={`${versao}-${atual?.versao}-${novidades?.contadores.carreira}`} />}
      {abaAtual === 'missoes' && liga.status !== 'ativa' && <p className="aviso">{t(`aluno.status.${liga.status}`)}</p>}
      {abaAtual === 'missoes' && liga.status === 'ativa' && <Missoes versao={`${versao}-${atual?.versao}-${novidades?.contadores.missoes}`} topo={<Token />} />}
      {abaAtual === 'gestao' && <Gestao versao={`${versao}-${atual?.versao}-${novidades?.contadores.gestao}`} />}
      {abaAtual === 'mercado' && <Mercado versao={versao} />}
      {abaAtual === 'campeonato' && <Campeonato base="aluno" versao={versao} meuClube={clube.id} />}
      {abaAtual === 'elenco' && <Elenco versao={versao} />}
      {abaAtual === 'clube' && (
        <div>
          {liga.status !== 'encerrada' && <Identidade clube={clube} aoSalvar={setEstado} />}
          <TrocarPin />
          <section className="painel">
            <h2>{t('aluno.meus_dados.titulo')}</h2>
            <p>{t('aluno.meus_dados.texto')}</p>
            <a className="botao secundario" href={`${BASE_API}aluno/meus-dados`} download>{t('aluno.meus_dados.baixar')}</a>
          </section>
        </div>
      )}
      {!carreira && <Letreiro versao={versao} meuClube={clube.id} />}
    </Pagina>
  );
}
