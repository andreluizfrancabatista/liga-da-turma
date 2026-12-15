import { useCallback, useEffect, useId, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from './api.js';
import { t } from './i18n/index.js';

/** Executa uma ação assíncrona controlando "ocupado" e a mensagem de erro. */
export function useAcao() {
  const [ocupado, setOcupado] = useState(false);
  const [erro, setErro] = useState('');
  const executar = useCallback(async (acao) => {
    setOcupado(true);
    setErro('');
    try {
      await acao();
    } catch (e) {
      setErro(e.message);
    } finally {
      setOcupado(false);
    }
  }, []);
  return { ocupado, erro, setErro, executar };
}

/**
 * Busca dados da API e os mantém atualizados. Com `intervalo`, repete a consulta só enquanto a aba está
 * visível; uma falha passageira na repetição mantém os últimos dados na tela.
 */
export function useDados(caminho, { intervalo, aoDeslogar, versao } = {}) {
  const [dados, setDados] = useState(null);
  const [erro, setErro] = useState('');
  const deslogar = useRef(aoDeslogar);
  deslogar.current = aoDeslogar;
  useEffect(() => {
    let ativo = true;
    let relogio;
    let primeira = true;
    const buscar = async () => {
      clearTimeout(relogio);
      if (primeira || !document.hidden) {
        try {
          const novos = await api('GET', caminho);
          if (!ativo) return;
          setDados(novos);
          setErro('');
          primeira = false;
        } catch (e) {
          if (!ativo) return;
          if (e.codigo === 'nao_autenticado' && deslogar.current) return deslogar.current();
          if (primeira) setErro(e.message);
        }
      }
      if (ativo && intervalo) relogio = setTimeout(buscar, intervalo);
    };
    const aoVoltar = () => intervalo && !document.hidden && buscar();
    buscar();
    document.addEventListener('visibilitychange', aoVoltar);
    return () => {
      ativo = false;
      clearTimeout(relogio);
      document.removeEventListener('visibilitychange', aoVoltar);
    };
  }, [caminho, intervalo, versao]);
  return { dados, erro, setDados };
}

export function Pagina({ contexto, aoSair, children }) {
  return (
    <>
      <header className="topo">
        <Link to="/" className="marca">{t('geral.jogo')}</Link>
        {contexto && <span className="topo-contexto">{contexto}</span>}
        {aoSair && <button type="button" className="topo-sair" onClick={aoSair}>{t('geral.sair')}</button>}
      </header>
      <main>{children}</main>
    </>
  );
}

export function Campo({ rotulo, ajuda, ...resto }) {
  const id = useId();
  return (
    <div className="campo">
      <label htmlFor={id}>{rotulo}</label>
      <input id={id} aria-describedby={ajuda ? `${id}-ajuda` : undefined} required {...resto} />
      {ajuda && <small id={`${id}-ajuda`}>{ajuda}</small>}
    </div>
  );
}

export function CampoPin(props) {
  return <Campo type="password" inputMode="numeric" pattern="[0-9]{6,8}" maxLength={8} title={t('erros.pin_invalido')} {...props} />;
}

export function Erro({ children }) {
  return children ? <p className="erro" role="alert">{children}</p> : null;
}

export function Feito({ children }) {
  return <p className="feito" role="status">{children}</p>;
}

export function Escudo({ clube }) {
  return (
    <span className="escudo" aria-hidden="true"
      style={{ background: `linear-gradient(90deg, ${clube.cor_primaria} 50%, ${clube.cor_secundaria} 50%)` }} />
  );
}

export function Copiar({ texto }) {
  const [copiado, setCopiado] = useState(false);
  const copiar = async () => {
    await navigator.clipboard.writeText(texto);
    setCopiado(true);
    setTimeout(() => setCopiado(false), 2000);
  };
  return <button type="button" className="secundario" onClick={copiar}>{t(copiado ? 'geral.copiado' : 'geral.copiar')}</button>;
}

/** Janela de confirmação ou formulário curto. aoConfirmar recebe os campos do formulário. */
export function Janela({ titulo, texto, acao, perigo, aoConfirmar, aoFechar, cancelar, larga, children }) {
  const ref = useRef(null);
  const idTitulo = useId();
  const { ocupado, erro, executar } = useAcao();
  useEffect(() => {
    if (!ref.current.open) ref.current.showModal();
  }, []);
  const enviar = (evento) => {
    evento.preventDefault();
    const campos = Object.fromEntries(new FormData(evento.currentTarget));
    executar(() => aoConfirmar(campos));
  };
  return (
    <dialog ref={ref} className={larga ? 'larga' : undefined} aria-labelledby={idTitulo} onClose={aoFechar}>
      <form onSubmit={enviar}>
        <h2 id={idTitulo}>{titulo}</h2>
        {texto && <p>{texto}</p>}
        {children}
        <Erro>{erro}</Erro>
        <div className="botoes">
          <button type="button" className="secundario" onClick={aoFechar}>{cancelar ?? t(aoConfirmar ? 'geral.cancelar' : 'geral.fechar')}</button>
          {aoConfirmar && <button className={perigo ? 'perigo' : ''} disabled={ocupado}>{acao}</button>}
        </div>
      </form>
    </dialog>
  );
}

/** Navegação por seções dentro de uma tela. `prefixo` é a chave dos rótulos em pt-BR.json. */
export function Abas({ opcoes, atual, aoMudar, prefixo }) {
  return (
    <nav className="abas" aria-label={t(`${prefixo}.rotulo`)}>
      {opcoes.map((a) => (
        <button key={a} type="button" aria-current={a === atual ? 'page' : undefined} onClick={() => aoMudar(a)}>{t(`${prefixo}.${a}`)}</button>
      ))}
    </nav>
  );
}
