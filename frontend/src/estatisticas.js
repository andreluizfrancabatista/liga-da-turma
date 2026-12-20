/**
 * Estatísticas anônimas de uso no Umami (stats.andrebatista.dev.br), só depois do aceite.
 *
 * O website-id vem da API (UMAMI_WEBSITE_ID no .env da VPS); sem ele, nada é carregado. O script também não é
 * carregado se o navegador pede para não rastrear (Do Not Track ou Global Privacy Control). Os eventos levam
 * só o nome e, às vezes, o módulo: nunca nome, clube, código da liga ou texto digitado.
 *
 * Eventos: liga_criada, rodada_aberta, rodada_fechada, decisao_tomada, relatorio_enviado, telao_iniciado.
 * tarefa_enviada e tarefa_correta acontecem no Colab e são contados pelo servidor (backend/app/estatisticas.py).
 */
import { api } from './api.js';

const CHAVE = 'liga-estatisticas';
// Mude quando a política de privacidade mudar no que diz respeito às estatísticas: todos são perguntados de novo
export const VERSAO_POLITICA = 1;

let config;
let carregado = false;
const pendentes = [];

function lerEscolha() {
  try {
    const escolha = JSON.parse(localStorage.getItem(CHAVE));
    return escolha?.versao === VERSAO_POLITICA ? escolha : null;
  } catch {
    return null;
  }
}

export function naoRastrear() {
  return navigator.doNotTrack === '1' || navigator.globalPrivacyControl === true;
}

function carregar() {
  if (carregado || !config?.website_id || naoRastrear()) return;
  carregado = true;
  const script = document.createElement('script');
  script.defer = true;
  script.src = config.script;
  script.dataset.websiteId = config.website_id;
  script.dataset.domains = config.dominio;
  script.dataset.doNotTrack = 'true';
  script.dataset.excludeSearch = 'true';
  script.dataset.excludeHash = 'true';
  script.addEventListener('load', () => {
    while (pendentes.length) registrar(...pendentes.shift());
  });
  document.head.append(script);
}

/** Busca a configuração uma vez e carrega o Umami se a pessoa já aceitou. */
let buscando;

export async function iniciar() {
  // Uma busca só, mesmo com vários componentes chamando ao mesmo tempo
  buscando ??= api('GET', 'estatisticas').catch(() => null).then((c) => { config = c; });
  await buscando;
  if (lerEscolha()?.aceito) carregar();
  return config;
}

export function disponivel() {
  return Boolean(config?.website_id) && !naoRastrear();
}

export function aceitou() {
  return Boolean(lerEscolha()?.aceito);
}

/** Pergunta só se as estatísticas estão ligadas no servidor, o navegador não recusa e ainda não há escolha. */
export function precisaPerguntar() {
  return disponivel() && lerEscolha() === null;
}

export function escolher(aceito) {
  try {
    localStorage.setItem(CHAVE, JSON.stringify({ aceito, versao: VERSAO_POLITICA, em: new Date().toISOString() }));
  } catch {
    // sem armazenamento local: vale só para esta visita
  }
  if (aceito) carregar();
}

export function registrar(nome, dados) {
  if (!carregado || !aceitou()) return;
  if (window.umami?.track) {
    try {
      window.umami.track(nome, dados);
    } catch {
      // um problema no Umami nunca atrapalha o jogo
    }
  } else if (pendentes.length < 20) {
    pendentes.push([nome, dados]);
  }
}
