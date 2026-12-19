/**
 * Arte do jogo. Cada arquivo em public/arte/ começa como um placeholder (retângulo com o nome e as dimensões).
 * Para a arte aparecer, basta trocar o arquivo por outro com o mesmo nome (lista completa no SPRITES.md).
 */
export function arte(caminho) {
  return `${import.meta.env.BASE_URL}arte/${caminho}`;
}

/** Imagem da arte. `largura` e `altura` são as dimensões finais do arquivo, para a página não pular ao carregar. */
export function Arte({ caminho, largura, altura, alt = '', className }) {
  return <img src={arte(caminho)} width={largura} height={altura} alt={alt} className={className} decoding="async" />;
}
