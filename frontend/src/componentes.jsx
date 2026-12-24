import { useCallback, useEffect, useId, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from './api.js';
import { Arte } from './arte.jsx';
import * as estatisticas from './estatisticas.js';
import { t } from './i18n/index.js';

export { Escudo } from './escudo/Escudo.jsx';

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
      if (!caminho) return; // sem caminho: nada a buscar (por exemplo, dado que só existe no modo carreira)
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

/** Moldura das telas. `fundo` é um cenário de public/arte/cenarios/ (sem a extensão). */
export function Pagina({ contexto, aoSair, fundo = 'estadio-dia', children }) {
  return (
    <>
      <div className="fundo" aria-hidden="true"><Arte caminho={`cenarios/${fundo}.webp`} largura={1344} altura={756} /></div>
      <header className="topo">
        <Link to="/" className="marca">
          <Arte caminho="marca/logo-jogo.png" largura={512} altura={512} />
          {t('marca.liga')} <span>{t('marca.da_turma')}</span>
        </Link>
        {contexto && <span className="topo-contexto">{contexto}</span>}
        {aoSair && <button type="button" className="topo-sair" onClick={aoSair}>{t('geral.sair')}</button>}
      </header>
      <main>{children}</main>
      <Rodape />
      <AvisoEstatisticas />
    </>
  );
}

const LEGAL = `${import.meta.env.BASE_URL}legal`;

/** Aviso de estatísticas: aparece até a pessoa escolher. Não bloqueia nada; sem aceite, o Umami nem carrega. */
function AvisoEstatisticas() {
  const [mostrar, setMostrar] = useState(false);
  useEffect(() => {
    let ativo = true;
    estatisticas.iniciar().then(() => ativo && setMostrar(estatisticas.precisaPerguntar()));
    return () => { ativo = false; };
  }, []);
  if (!mostrar) return null;
  const escolher = (aceito) => {
    estatisticas.escolher(aceito);
    setMostrar(false);
  };
  return (
    <section className="aviso-estatisticas" aria-label={t('privacidade.aviso_titulo')}>
      <p>
        <strong>{t('privacidade.aviso_titulo')}</strong> {t('privacidade.aviso_texto')}{' '}
        <a href={`${LEGAL}/privacidade.html`} target="_blank" rel="noreferrer">{t('privacidade.saiba_mais')}</a>
      </p>
      <div className="botoes">
        <button type="button" className="secundario" onClick={() => escolher(false)}>{t('privacidade.recusar')}</button>
        <button type="button" onClick={() => escolher(true)}>{t('privacidade.aceitar')}</button>
      </div>
    </section>
  );
}

/** Rodapé com privacidade, termos e a escolha sobre estatísticas, que pode mudar a qualquer momento. */
function Rodape() {
  const [, atualizar] = useState(0);
  useEffect(() => {
    estatisticas.iniciar().then(() => atualizar((n) => n + 1));
  }, []);
  const mudar = () => {
    estatisticas.escolher(!estatisticas.aceitou());
    if (!estatisticas.aceitou()) window.location.reload(); // descarrega o script do Umami já carregado
    atualizar((n) => n + 1);
  };
  return (
    <footer className="rodape">
      <a href={`${LEGAL}/privacidade.html`}>{t('privacidade.politica')}</a>
      <a href={`${LEGAL}/termos.html`}>{t('privacidade.termos')}</a>
      {estatisticas.disponivel() && (
        <button type="button" className="texto" onClick={mudar}>
          {t(estatisticas.aceitou() ? 'privacidade.desligar' : 'privacidade.ligar')}
        </button>
      )}
    </footer>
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
/** `marcas`: abas com novidade, que ganham um ponto de aviso até serem abertas. */
export function Abas({ opcoes, atual, aoMudar, prefixo, marcas = {} }) {
  return (
    <nav className="abas" aria-label={t(`${prefixo}.rotulo`)}>
      {opcoes.map((a) => (
        <button key={a} type="button" aria-current={a === atual ? 'page' : undefined} onClick={() => aoMudar(a)}>
          {t(`${prefixo}.${a}`)}
          {marcas[a] && <span className="marca-novidade" role="status" aria-label={t('geral.novidade')} />}
        </button>
      ))}
    </nav>
  );
}

/** Barras de comparação no estilo das transmissões: valor da casa, barras proporcionais e valor de fora. */
export function Comparacao({ linhas, cores }) {
  const decimal = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 2 });
  return (
    <div className="comparacao">
      {linhas.map(({ rotulo, casa, fora }) => {
        const total = casa + fora || 1;
        return (
          <div key={rotulo} className="linha">
            <span className="rotulo">{rotulo}</span>
            <span className="valor">{decimal.format(casa)}</span>
            <span className="barras" aria-hidden="true">
              <span style={{ width: `${(100 * casa) / total}%`, background: cores[0] }} />
              <span style={{ width: `${(100 * fora) / total}%`, background: cores[1] }} />
            </span>
            <span className="valor">{decimal.format(fora)}</span>
          </div>
        );
      })}
    </div>
  );
}

/** Cor do clube que aparece bem sobre fundo escuro: a primária, ou a secundária se a primária for escura demais. */
export function corVisivel(clube) {
  const luz = (hex) => {
    const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  return luz(clube.cor_primaria) < 45 ? clube.cor_secundaria : clube.cor_primaria;
}
