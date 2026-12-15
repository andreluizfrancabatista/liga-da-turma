import { useCallback, useEffect, useId, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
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
export function Janela({ titulo, texto, acao, perigo, aoConfirmar, aoFechar, children }) {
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
    <dialog ref={ref} aria-labelledby={idTitulo} onClose={aoFechar}>
      <form onSubmit={enviar}>
        <h2 id={idTitulo}>{titulo}</h2>
        {texto && <p>{texto}</p>}
        {children}
        <Erro>{erro}</Erro>
        <div className="botoes">
          <button type="button" className="secundario" onClick={aoFechar}>{t(aoConfirmar ? 'geral.cancelar' : 'geral.fechar')}</button>
          {aoConfirmar && <button className={perigo ? 'perigo' : ''} disabled={ocupado}>{acao}</button>}
        </div>
      </form>
    </dialog>
  );
}
