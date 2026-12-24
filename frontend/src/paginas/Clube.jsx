import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api, BASE_API } from '../api.js';
import { Arte } from '../arte.jsx';
import { Abas, Campo, CampoPin, Copiar, Erro, Escudo, Feito, Janela, Pagina, useAcao, useDados } from '../componentes.jsx';
import EditorEscudo from '../escudo/Editor.jsx';
import { numero, t } from '../i18n/index.js';
import ComoFunciona from './ComoFunciona.jsx';
import Carreira from './Carreira.jsx';
import Gestao from './Gestao.jsx';
import Mercado from './Mercado.jsx';
import Missoes from './Missoes.jsx';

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

const ABAS = ['carreira', 'missoes', 'gestao', 'mercado', 'clube', 'como'];

export default function Clube() {
  const navegar = useNavigate();
  const deslogar = () => navegar('/voltar', { replace: true });
  // Consulta leve e frequente. Quando a situação muda, os dados maiores são buscados de novo.
  const { dados: atual } = useDados('aluno/versao', { intervalo: 5000, aoDeslogar: deslogar });
  const versao = atual?.versao ?? '';
  const { dados: estado, erro, setDados: setEstado } = useDados('aluno/estado', { aoDeslogar: deslogar, versao });
  const { dados: progresso } = useDados('aluno/progresso', { versao });
  const [aba, setAba] = useState(null);
  const { dados: novidades, setDados: setNovidades } = useDados(estado ? 'aluno/carreira/novidades' : null, { intervalo: 15000 });
  const abaAtual = aba ?? ABAS[0];
  // Aba aberta com novidade: marca como vista (a marca some)
  useEffect(() => {
    if (novidades?.novas[abaAtual]) {
      api('POST', `aluno/carreira/novidades/${abaAtual}`).then(setNovidades, () => {});
    }
  }, [abaAtual, novidades, setNovidades]);
  const sair = async () => {
    await api('POST', 'aluno/logout').catch(() => {});
    navegar('/');
  };
  if (!estado || !atual) return <Pagina fundo="sala-de-analise">{erro ? <Erro>{erro}</Erro> : <p>{t('geral.carregando')}</p>}</Pagina>;
  const { clube, liga } = estado;
  return (
    <Pagina contexto={liga.nome} aoSair={sair} fundo="sala-de-analise">
      <div className="cabecalho-clube">
        <Escudo clube={clube} tamanho="grande" />
        <div>
          <h1>{clube.nome}</h1>
          <p>{t('aluno.ola', { nome: estado.nome })}</p>
          {progresso && <Nivel progresso={progresso} />}
        </div>
      </div>
      <Abas opcoes={ABAS} atual={abaAtual} aoMudar={setAba} prefixo="aluno.abas" marcas={novidades?.novas} />
      {abaAtual === 'carreira' && <Carreira versao={`${versao}-${novidades?.contadores.carreira}`} />}
      {abaAtual === 'missoes' && liga.status !== 'ativa' && <p className="aviso">{t(`aluno.status.${liga.status}`)}</p>}
      {abaAtual === 'missoes' && liga.status === 'ativa' && <Missoes versao={`${versao}-${novidades?.contadores.missoes}`} topo={<Token />} />}
      {abaAtual === 'gestao' && <Gestao versao={`${versao}-${novidades?.contadores.gestao}`} />}
      {abaAtual === 'mercado' && <Mercado versao={versao} />}
      {abaAtual === 'como' && <ComoFunciona />}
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
    </Pagina>
  );
}
