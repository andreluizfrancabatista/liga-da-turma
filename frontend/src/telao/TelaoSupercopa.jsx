import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { api } from '../api.js';
import { Arte } from '../arte.jsx';
import { Erro, Escudo } from '../componentes.jsx';
import { t } from '../i18n/index.js';
import './telao.css';

/** Placar de um confronto, revelado com um pequeno atraso para criar suspense. */
function Jogo({ c, quem, ordem }) {
  const a = quem[c.a];
  const b = c.b === null ? null : quem[c.b];
  const lado = (p, gols, penaltis, venceu) => (
    <span className={`tsc-time${venceu ? ' tsc-venceu' : ''}`}>
      {p ? <><Escudo clube={p} tamanho="medio" /><span className="tv-nome">{p.clube}</span></> : <span className="tv-nome">{t('supercopa.folga')}</span>}
      {gols !== undefined && <b>{gols}{penaltis !== null && penaltis !== undefined && <small> ({penaltis})</small>}</b>}
    </span>
  );
  return (
    <li className="tsc-jogo" style={{ animationDelay: `${ordem * 0.9}s` }}>
      {lado(a, c.folga ? undefined : c.gols_a, c.penaltis_a, c.vencedor === c.a)}
      {lado(b, c.folga ? undefined : c.gols_b, c.penaltis_b, !c.folga && c.vencedor === c.b)}
    </li>
  );
}

/** Telão da Supercopa: as fases uma a uma e o campeão. Sem notas nem chances, porque é projetado para a turma. */
export default function TelaoSupercopa() {
  const { id } = useParams();
  const navegar = useNavigate();
  const [dados, setDados] = useState(null);
  const [erro, setErro] = useState('');
  const [passo, setPasso] = useState(-1); // -1: capa; 0..n-1: fases; n: campeão
  useEffect(() => {
    api('GET', `ligas/${id}/supercopa`).then(setDados, (e) =>
      e.codigo === 'nao_autenticado' ? navegar('/professor/login', { replace: true }) : setErro(e.message));
  }, [id, navegar]);
  const total = dados?.sorteada ? dados.fases.length : 0;
  const avancar = useCallback(() => setPasso((p) => Math.min(p + 1, total)), [total]);
  useEffect(() => {
    const tecla = (evento) => {
      if (evento.key === 'ArrowRight') avancar();
      else if (evento.key.toLowerCase() === 'f') document.documentElement.requestFullscreen?.();
      else return;
      evento.preventDefault();
    };
    window.addEventListener('keydown', tecla);
    return () => window.removeEventListener('keydown', tecla);
  }, [avancar]);

  if (!dados) return <div className="telao"><div className="tv-capa">{erro ? <Erro>{erro}</Erro> : <p>{t('geral.carregando')}</p>}</div></div>;
  const quem = Object.fromEntries((dados.participantes ?? []).map((p) => [p.aluno_id, p]));
  const campeao = dados.sorteada ? quem[dados.campeao] : null;
  const fase = passo >= 0 && passo < total ? dados.fases[passo] : null;
  return (
    <div className="telao">
      <div className="tv-fundo" aria-hidden="true">
        <Arte caminho={`cenarios/${passo >= total && passo >= 0 ? 'estudio' : 'estadio-noite'}.webp`} largura={1344} altura={756} />
      </div>
      {passo === -1 && (
        <div className="tv-capa">
          <Arte caminho="marca/logo-emissora.png" largura={512} altura={512} />
          <span className="tv-abertura-emissora">{t('marca.emissora_apresenta')}</span>
          <h1>{t('supercopa.titulo')}</h1>
          {dados.sorteada ? (
            <>
              <p>{t('supercopa.telao.apresenta')}</p>
              {campeao
                ? <button type="button" onClick={avancar} autoFocus>{t('supercopa.telao.iniciar')}</button>
                : <p>{t('supercopa.sem_aprovados')}</p>}
              <small>{t('supercopa.telao.atalhos')}</small>
            </>
          ) : <p>{t('supercopa.telao.sem_sorteio')}</p>}
        </div>
      )}
      {fase && (
        <div className="tsc-fase" key={fase.nome}>
          <h1>{t(`supercopa.fases.${fase.nome}`)}</h1>
          <ul>{fase.confrontos.map((c, i) => <Jogo key={i} c={c} quem={quem} ordem={i} />)}</ul>
          <button type="button" onClick={avancar}>{t(passo + 1 < total ? 'supercopa.telao.proxima' : 'supercopa.telao.campeao')}</button>
        </div>
      )}
      {campeao && passo >= total && passo >= 0 && (
        <div className="tsc-campeao">
          <small>{t('supercopa.campeao')}</small>
          <Escudo clube={campeao} tamanho="enorme" />
          <h1>{campeao.clube}</h1>
          <p>{campeao.aluno} · {campeao.estado}</p>
        </div>
      )}
      <nav className="tv-controles" aria-label={t('telao.controles')}>
        <Link to={`/professor/ligas/${id}`}>{t('supercopa.telao.sair')}</Link>
      </nav>
    </div>
  );
}
