import { t } from './i18n/index.js';

export const BASE_API = `${import.meta.env.BASE_URL}api/v1/`;

export class ErroApi extends Error {
  constructor(codigo, detalhes) {
    super(t(`erros.${codigo}`, detalhes));
    this.codigo = codigo;
  }
}

export async function api(metodo, caminho, corpo) {
  let resposta;
  try {
    resposta = await fetch(BASE_API + caminho, {
      method: metodo,
      credentials: 'same-origin',
      headers: { 'X-Liga': '1', ...(corpo && { 'Content-Type': 'application/json' }) },
      body: corpo && JSON.stringify(corpo),
    });
  } catch {
    throw new ErroApi('sem_conexao');
  }
  if (resposta.status === 204) return null;
  // Se o Nginx responder no lugar da API (por exemplo, durante uma atualização), não vem JSON
  const dados = await resposta.json().catch(() => null);
  if (!resposta.ok || dados === null) throw new ErroApi(dados?.erro ?? 'erro_interno', dados?.detalhes);
  return dados;
}
