import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { api } from '../api.js';
import * as estatisticas from '../estatisticas.js';
import { Arte } from '../arte.jsx';
import { Comparacao, corVisivel, Erro, Escudo, Feito, useAcao } from '../componentes.jsx';
import { t } from '../i18n/index.js';
import { TabelaClassificacao } from '../transmissao.jsx';
import {
  avancar, FALAS, inicio, montarRoteiro, partidaEmDestaque, placares, pular, variacoes, variante, VELOCIDADES,
} from './roteiro.js';
import './telao.css';

function falaDoLance(lance, partida) {
  const [clube, rival] = lance.lado === 'mandante' ? [partida.mandante, partida.visitante] : [partida.visitante, partida.mandante];
  let tipo = lance.tipo;
  if (tipo === 'gol' && lance.origem === 'penalti') tipo = 'gol_penalti';
  else if (tipo === 'gol' && lance.assistencia) tipo = 'gol_assistencia';
  const n = variante(FALAS[tipo], tipo, lance.minuto, lance.jogador ?? '', clube.nome);
  return t(`telao.narracao.${tipo}_${n}`, {
    jogador: lance.jogador ?? t('telao.um_jogador'), assistencia: lance.assistencia, clube: clube.nome, rival: rival.nome, minuto: lance.minuto,
  });
}

function poseDoNarrador(lance) {
  if (!lance) return 'neutro';
  return lance.tipo === 'gol' ? 'gol' : 'surpresa';
}

function Tarja({ quem, pose, titulo, children }) {
  return (
    <div className="tv-tarja">
      <Arte caminho={`personagens/${quem}-${pose}.png`} largura={600} altura={600} className="tv-rosto" />
      <div className="tv-tarja-texto">
        <span className="tv-tarja-nome">{titulo}</span>
        <p aria-live="polite">{children}</p>
      </div>
    </div>
  );
}

function Topo({ telao, rotulo, relogio, aoVivo }) {
  return (
    <header className="tv-topo">
      <span className="tv-emissora"><Arte caminho="marca/logo-emissora.png" largura={512} altura={512} />{t('marca.emissora')}</span>
      {aoVivo && <span className="tv-ao-vivo">{t('telao.ao_vivo')}</span>}
      <span className="tv-rotulo">{rotulo}</span>
      {relogio !== undefined && <span className="tv-relogio">{relogio}</span>}
      <span className="tv-liga">{telao.liga}</span>
    </header>
  );
}

function Grade({ partidas, gols, destaque, fim }) {
  const colunas = partidas.length <= 4 ? 1 : partidas.length <= 12 ? 2 : 3;
  const linhas = Math.ceil(partidas.length / colunas);
  return (
    <ol className={fim ? 'tv-grade tv-grade-fim' : 'tv-grade'} style={{ '--colunas': colunas, '--linhas': linhas }}>
      {partidas.map((p, i) => {
        const marcou = destaque?.tipo === 'gol' && destaque.partida === i ? destaque.lado : null;
        return (
          <li key={p.id} className={marcou ? 'tv-jogo tv-marcou' : 'tv-jogo'}>
            <span className={marcou === 'mandante' ? 'tv-time casa tv-fez' : 'tv-time casa'}>
              <span className="tv-nome">{p.mandante.nome}</span><Escudo clube={p.mandante} />
            </span>
            <b className="tv-gols">{gols[i][0]}<i>x</i>{gols[i][1]}</b>
            <span className={marcou === 'visitante' ? 'tv-time tv-fez' : 'tv-time'}>
              <Escudo clube={p.visitante} /><span className="tv-nome">{p.visitante.nome}</span>
            </span>
            {fim && <span className="tv-fim">{t('telao.fim')}</span>}
          </li>
        );
      })}
    </ol>
  );
}

function DestaqueGol({ lance, partida, gols }) {
  const clube = lance.lado === 'mandante' ? partida.mandante : partida.visitante;
  return (
    <div className="tv-gol" role="alert" style={{ '--cor': corVisivel(clube), '--cor2': clube.cor_secundaria }}>
      <div className="tv-gol-faixa">
        <Escudo clube={clube} tamanho="enorme" />
        <div>
          <strong>{t('telao.gol')}</strong>
          <span className="tv-gol-quem">{lance.jogador}</span>
          <span className="tv-gol-clube">{clube.nome} {lance.minuto}&prime;</span>
          <span className="tv-gol-placar">{partida.mandante.nome} {gols[0]} x {gols[1]} {partida.visitante.nome}</span>
        </div>
        <Arte caminho="jogadores/comemoracao.png" largura={800} altura={800} className="tv-gol-jogador" />
      </div>
    </div>
  );
}

function Jornada({ telao, bloco, estado }) {
  const gols = placares(bloco, estado.indice);
  const { destaque, ultimo } = estado;
  const partidaDoUltimo = ultimo && bloco.partidas[ultimo.partida];
  const minuto = Math.floor(estado.minuto);
  return (
    <>
      <Topo telao={telao} aoVivo rotulo={t('telao.jornada', { numero: bloco.numero })} relogio={`${minuto}'`} />
      <Grade partidas={bloco.partidas} gols={gols} destaque={destaque} />
      {destaque?.tipo === 'gol' && <DestaqueGol lance={destaque} partida={bloco.partidas[destaque.partida]} gols={gols[destaque.partida]} />}
      {destaque?.tipo === 'intervalo' && <div className="tv-intervalo">{t('telao.intervalo')}</div>}
      <Tarja quem="narrador" pose={poseDoNarrador(destaque?.tipo === 'gol' ? destaque : ultimo)} titulo={t('marca.narrador')}>
        {ultimo && partidaDoUltimo ? falaDoLance(ultimo, partidaDoUltimo) : t('telao.narracao.inicio')}
      </Tarja>
    </>
  );
}

function FimDaJornada({ telao, bloco }) {
  const gols = bloco.partidas.map((p) => [p.gols_mandante, p.gols_visitante]);
  const p = partidaEmDestaque(bloco.partidas);
  const n = p.numeros;
  return (
    <>
      <Topo telao={telao} rotulo={t('telao.fim_jornada', { numero: bloco.numero })} />
      <Grade partidas={bloco.partidas} gols={gols} fim />
      <div className="tv-tarja tv-tarja-numeros">
        <Arte caminho="personagens/comentarista-neutra.png" largura={600} altura={600} className="tv-rosto" />
        <div className="tv-tarja-texto">
          <span className="tv-tarja-nome">{t('marca.comentarista')}</span>
          <p>{t('telao.comentario_jogo', { casa: p.mandante.nome, fora: p.visitante.nome, gc: p.gols_mandante, gf: p.gols_visitante })}</p>
          <Comparacao cores={[corVisivel(p.mandante), corVisivel(p.visitante)]} linhas={[
            { rotulo: t('partida.posse'), casa: n.posse[0], fora: n.posse[1] },
            { rotulo: t('partida.finalizacoes'), casa: n.finalizacoes[0], fora: n.finalizacoes[1] },
            { rotulo: t('partida.no_alvo'), casa: n.no_alvo[0], fora: n.no_alvo[1] },
            { rotulo: t('partida.xg'), casa: n.xg[0], fora: n.xg[1] },
          ]} />
        </div>
      </div>
    </>
  );
}

function Tabela({ telao, id }) {
  const [publicada, setPublicada] = useState(false);
  const { ocupado, erro, executar } = useAcao();
  const anteriores = useMemo(() => Object.fromEntries(telao.tabela_antes.map((l) => [l.clube.id, l.posicao])), [telao]);
  const mudancas = variacoes(telao.tabela_antes, telao.tabela_depois);
  const lider = telao.tabela_depois[0];
  const maior = telao.tabela_depois.reduce((a, b) => (mudancas[b.clube.id] > mudancas[a.clube.id] ? b : a));
  const publicar = () => executar(async () => {
    await api('POST', `ligas/${id}/rodadas/${telao.rodada.numero}/publicar`);
    setPublicada(true);
  });
  return (
    <>
      <Topo telao={telao} rotulo={t('telao.classificacao')} />
      <div className="tv-tabela">
        <div className="tv-tabela-lista" style={{ '--tv-clubes': telao.tabela_depois.length }}><TabelaClassificacao linhas={telao.tabela_depois} anteriores={anteriores} atraso={600} duracao={2200} /></div>
        <aside className="tv-lider">
          <Arte caminho="trofeu.png" largura={800} altura={1000} className="tv-trofeu" />
          <Escudo clube={lider.clube} tamanho="enorme" />
          <strong>{lider.clube.nome}</strong>
          <span>{t('telao.lider', { pontos: lider.pontos })}</span>
          {telao.pode_publicar && !publicada && (
            <div className="tv-publicar">
              <p>{t('telao.publicar_texto')}</p>
              <button type="button" disabled={ocupado} onClick={publicar}>{t('telao.publicar')}</button>
              <Erro>{erro}</Erro>
            </div>
          )}
          {publicada && <div className="tv-publicar"><Feito>{t('telao.publicada')}</Feito></div>}
        </aside>
      </div>
      <Tarja quem="comentarista" pose="analise" titulo={t('marca.comentarista')}>
        {mudancas[maior.clube.id] > 0
          ? t('telao.comentario_tabela', { clube: maior.clube.nome, total: mudancas[maior.clube.id] })
          : t('telao.comentario_tabela_estavel')}
      </Tarja>
    </>
  );
}

function Abertura({ telao }) {
  const numeros = telao.jornadas.map((j) => j.numero);
  return (
    <div className="tv-abertura">
      <div className="faixas" aria-hidden="true"><span /><span /><span /><span /><span /></div>
      <div className="tv-abertura-conteudo">
        <Arte caminho="marca/logo-emissora.png" largura={512} altura={512} />
        <span className="tv-abertura-emissora">{t('marca.emissora_apresenta')}</span>
        <h1>{t('vinheta.rodada', { numero: telao.rodada.numero })}</h1>
        <p>{t(numeros.length > 1 ? 'telao.jornadas' : 'telao.jornada', { numero: numeros.join(t('telao.e')) })}</p>
      </div>
      <Arte caminho="jogadores/chute.png" largura={800} altura={800} className="tv-abertura-jogador" />
    </div>
  );
}

function Capa({ telao, aoIniciar }) {
  return (
    <div className="tv-capa">
      <Arte caminho="marca/logo-emissora.png" largura={512} altura={512} />
      <span className="tv-abertura-emissora">{t('marca.emissora_apresenta')}</span>
      <h1>{telao.liga}</h1>
      {telao.rodada ? (
        <>
          <p>{t('vinheta.rodada', { numero: telao.rodada.numero })}: {t(`modulos.${telao.rodada.modulo}.titulo`)}</p>
          {telao.rodada.status === 'publicada' && <p className="tv-reprise">{t('telao.reprise')}</p>}
          <button type="button" onClick={aoIniciar} autoFocus>{t('telao.iniciar')}</button>
          <small>{t('telao.atalhos')}</small>
        </>
      ) : <p>{t('telao.sem_rodada')}</p>}
    </div>
  );
}

function Controles({ rodando, velocidade, aoPausar, aoVelocidade, aoPular, aoRecomecar, id }) {
  const telaCheia = () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.());
  return (
    <nav className="tv-controles" aria-label={t('telao.controles')}>
      <button type="button" onClick={aoPausar}>{t(rodando ? 'telao.pausar' : 'telao.continuar')}</button>
      <button type="button" onClick={aoVelocidade} aria-label={t('telao.velocidade', { valor: velocidade })}>{velocidade}x</button>
      <button type="button" onClick={aoPular}>{t('telao.pular')}</button>
      <button type="button" onClick={aoRecomecar}>{t('telao.recomecar')}</button>
      <button type="button" onClick={telaCheia}>{t('telao.tela_cheia')}</button>
      <Link to={`/professor/ligas/${id}`}>{t('telao.sair')}</Link>
    </nav>
  );
}

/** Telão: transmissão do fechamento da rodada, para projetar em aula. Só o professor da liga acessa. */
export default function Telao() {
  const { id } = useParams();
  const navegar = useNavigate();
  const [telao, setTelao] = useState(null);
  const [erro, setErro] = useState('');
  const [estado, setEstado] = useState(null);
  const [rodando, setRodando] = useState(false);
  const [velocidade, setVelocidade] = useState(1);
  const [parado, setParado] = useState(false);
  const relogio = useRef(null);
  useEffect(() => {
    estatisticas.iniciar();
    api('GET', `ligas/${id}/telao`).then(setTelao, (e) =>
      e.codigo === 'nao_autenticado' ? navegar('/professor/login', { replace: true }) : setErro(e.message));
  }, [id, navegar]);
  const roteiro = useMemo(() => telao && montarRoteiro(telao), [telao]);

  useEffect(() => {
    if (!rodando || !roteiro) return undefined;
    let anterior = performance.now();
    let quadro;
    const passo = (agora) => {
      const segundos = Math.min(0.25, (agora - anterior) / 1000) * velocidade;
      anterior = agora;
      setEstado((e) => avancar(roteiro, e, segundos));
      quadro = requestAnimationFrame(passo);
    };
    quadro = requestAnimationFrame(passo);
    return () => cancelAnimationFrame(quadro);
  }, [rodando, roteiro, velocidade]);

  const iniciar = useCallback(() => {
    setEstado(inicio(roteiro));
    setRodando(true);
    estatisticas.registrar('telao_iniciado');
  }, [roteiro]);
  const pausar = useCallback(() => setRodando((r) => !r), []);
  const acelerar = useCallback(() => setVelocidade((v) => VELOCIDADES[(VELOCIDADES.indexOf(v) + 1) % VELOCIDADES.length]), []);
  const saltar = useCallback(() => setEstado((e) => (e ? pular(roteiro, e) : e)), [roteiro]);

  // Atalhos: espaço pausa, seta para a direita pula, + acelera, F tela cheia
  useEffect(() => {
    const tecla = (evento) => {
      if (!estado || evento.target.closest?.('button, a, input')) return;
      if (evento.key === ' ') pausar();
      else if (evento.key === 'ArrowRight') saltar();
      else if (evento.key === '+') acelerar();
      else if (evento.key.toLowerCase() === 'f') document.documentElement.requestFullscreen?.();
      else return;
      evento.preventDefault();
    };
    window.addEventListener('keydown', tecla);
    return () => window.removeEventListener('keydown', tecla);
  }, [estado, pausar, saltar, acelerar]);

  // Os controles somem depois de alguns segundos sem mexer o mouse, para não aparecer na projeção
  const mexeu = () => {
    setParado(false);
    clearTimeout(relogio.current);
    relogio.current = setTimeout(() => setParado(true), 3000);
  };
  useEffect(() => () => clearTimeout(relogio.current), []);

  if (!telao) return <div className="telao"><div className="tv-capa">{erro ? <Erro>{erro}</Erro> : <p>{t('geral.carregando')}</p>}</div></div>;
  const bloco = estado && roteiro[estado.bloco];
  return (
    <div className={parado && estado ? 'telao tv-sem-mouse' : 'telao'} onMouseMove={mexeu}>
      <div className="tv-fundo" aria-hidden="true">
        <Arte caminho={`cenarios/${bloco?.tipo === 'tabela' ? 'estudio' : 'estadio-noite'}.webp`} largura={1344} altura={756} />
      </div>
      {!estado && <Capa telao={telao} aoIniciar={iniciar} />}
      {bloco?.tipo === 'abertura' && <Abertura telao={telao} />}
      {bloco?.tipo === 'jornada' && <Jornada telao={telao} bloco={bloco} estado={estado} />}
      {bloco?.tipo === 'fim_jornada' && <FimDaJornada telao={telao} bloco={bloco} />}
      {bloco?.tipo === 'tabela' && <Tabela telao={telao} id={id} />}
      {estado && (
        <Controles id={id} rodando={rodando} velocidade={velocidade} aoPausar={pausar} aoVelocidade={acelerar} aoPular={saltar} aoRecomecar={iniciar} />
      )}
    </div>
  );
}
