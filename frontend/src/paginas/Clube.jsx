import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api } from '../api.js';
import { Campo, CampoPin, Copiar, Erro, Escudo, Feito, Janela, Pagina, useAcao, useDados } from '../componentes.jsx';
import { t } from '../i18n/index.js';
import Campeonato from './Campeonato.jsx';
import Elenco from './Elenco.jsx';

function Identidade({ clube, aoSalvar }) {
  const { ocupado, erro, executar } = useAcao();
  const [salvo, setSalvo] = useState(false);
  const enviar = (evento) => {
    evento.preventDefault();
    const dados = Object.fromEntries(new FormData(evento.currentTarget));
    setSalvo(false);
    executar(async () => {
      aoSalvar(await api('PUT', 'aluno/clube', dados));
      setSalvo(true);
    });
  };
  return (
    <form className="painel" onSubmit={enviar}>
      <h2>{t('aluno.identidade.titulo')}</h2>
      <Campo name="nome" rotulo={t('entrar.clube')} ajuda={t('aluno.identidade.aviso')} defaultValue={clube.nome} minLength={3} maxLength={30} />
      <div className="cores">
        <Campo name="cor_primaria" type="color" rotulo={t('aluno.identidade.cor_primaria')} defaultValue={clube.cor_primaria} />
        <Campo name="cor_secundaria" type="color" rotulo={t('aluno.identidade.cor_secundaria')} defaultValue={clube.cor_secundaria} />
      </div>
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

function Rodada({ atual, liga }) {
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
          </dl>
          {rodada.com_sujeira && <p>{t('aluno.rodada.sujeira')}</p>}
        </>
      ) : liga.status === 'ativa' && <p>{t('aluno.rodada.nenhuma')}</p>}
      {jogos.length > 0 && (
        <>
          <h3>{t(jogos.length > 1 ? 'aluno.rodada.proximos' : 'aluno.rodada.proximo')}</h3>
          <ul className="clubes">
            {jogos.map((j) => (
              <li key={j.jornada}>
                <Escudo clube={j.adversario} /> <b>{j.adversario.nome}</b>{' '}
                <small>{t('aluno.rodada.jornada', { numero: j.jornada })}, {t(j.mando ? 'aluno.rodada.em_casa' : 'aluno.rodada.fora')}</small>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

const ABAS = ['rodada', 'campeonato', 'elenco', 'clube'];

export default function Clube() {
  const navegar = useNavigate();
  const deslogar = () => navegar('/voltar', { replace: true });
  // Consulta leve e frequente. Quando a situação muda, os dados maiores são buscados de novo.
  const { dados: atual } = useDados('aluno/rodada', { intervalo: 5000, aoDeslogar: deslogar });
  const versao = atual ? `${atual.jornadas_publicadas}-${atual.rodada?.id}-${atual.rodada?.status}-${atual.jogos[0]?.jornada}` : '';
  const { dados: estado, erro, setDados: setEstado } = useDados('aluno/estado', { aoDeslogar: deslogar, versao });
  const [aba, setAba] = useState('rodada');
  const sair = async () => {
    await api('POST', 'aluno/logout').catch(() => {});
    navegar('/');
  };
  if (!estado || !atual) return <Pagina>{erro ? <Erro>{erro}</Erro> : <p>{t('geral.carregando')}</p>}</Pagina>;
  const { clube, liga } = estado;
  return (
    <Pagina contexto={liga.nome} aoSair={sair}>
      <div className="cabecalho-clube">
        <Escudo clube={clube} />
        <div>
          <h1>{clube.nome}</h1>
          <p>{t('aluno.ola', { nome: estado.nome })}</p>
        </div>
      </div>
      <nav className="abas" aria-label={t('aluno.abas.rotulo')}>
        {ABAS.map((a) => (
          <button key={a} type="button" aria-current={a === aba ? 'page' : undefined} onClick={() => setAba(a)}>{t(`aluno.abas.${a}`)}</button>
        ))}
      </nav>
      {aba === 'rodada' && (
        <>
          <p className="aviso">{t(`aluno.status.${liga.status}`)}</p>
          {liga.status === 'ativa' && <Rodada atual={atual} liga={liga} />}
          <Token />
        </>
      )}
      {aba === 'campeonato' && <Campeonato base="aluno" versao={versao} meuClube={clube.id} />}
      {aba === 'elenco' && <Elenco versao={versao} />}
      {aba === 'clube' && (
        <div className="estreito">
          {liga.status !== 'encerrada' && <Identidade clube={clube} aoSalvar={setEstado} />}
          <TrocarPin />
        </div>
      )}
    </Pagina>
  );
}
