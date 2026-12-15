import textos from './pt-BR.json' with { type: 'json' };

/** Busca um texto pela chave ("aluno.token.titulo") e troca {nome} pelos valores. */
export function t(chave, valores = {}) {
  const texto = chave.split('.').reduce((no, parte) => no?.[parte], textos);
  if (typeof texto !== 'string') return chave;
  return texto.replace(/\{(\w+)\}/g, (marca, nome) => valores[nome] ?? marca);
}

const formatoData = new Intl.DateTimeFormat('pt-BR', { dateStyle: 'short', timeStyle: 'short' });

export function data(iso) {
  return iso ? formatoData.format(new Date(iso)) : t('geral.nunca');
}

const formatoNumero = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 });

export function numero(valor) {
  return formatoNumero.format(valor);
}
