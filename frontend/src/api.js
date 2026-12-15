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
      // Com FormData (envio de imagem), o navegador define o Content-Type sozinho
      headers: { 'X-Liga': '1', ...(corpo && !(corpo instanceof FormData) && { 'Content-Type': 'application/json' }) },
      body: corpo instanceof FormData ? corpo : corpo && JSON.stringify(corpo),
    });
  } catch {
    throw new ErroApi('sem_conexao');
  }
  if (resposta.status === 204) return null;
  if (resposta.status === 413) throw new ErroApi('imagem_grande');
  // Se o Nginx responder no lugar da API (por exemplo, durante uma atualização), não vem JSON
  const dados = await resposta.json().catch(() => null);
  if (!resposta.ok || dados === null) throw new ErroApi(dados?.erro ?? 'erro_interno', dados?.detalhes);
  return dados;
}

/** Abre o notebook-modelo que está no GitHub. O aluno salva a própria cópia no Drive. */
export function linkColab(notebook) {
  return `https://colab.research.google.com/github/andreluizfrancabatista/liga-da-turma/blob/main/notebooks/${notebook}`;
}
