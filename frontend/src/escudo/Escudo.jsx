import { useId } from 'react';
import { arte } from '../arte.jsx';

// Formas e padrões em vetor, para usar as cores do clube. Área de desenho: 100 x 120.
export const FORMAS = {
  classico: 'M6 6 H94 V56 C94 86 74 104 50 115 C26 104 6 86 6 56 Z',
  frances: 'M6 6 H94 V74 Q94 110 50 115 Q6 110 6 74 Z',
  redondo: 'M50 12 A48 48 0 1 1 49.99 12 Z',
  hexagono: 'M50 4 L94 29 V91 L50 116 L6 91 V29 Z',
  losango: 'M50 3 L97 60 L50 117 L3 60 Z',
  flamula: 'M8 6 H92 V76 L50 116 L8 76 Z',
};

const XADREZ = [];
for (let linha = 0; linha < 4; linha += 1) {
  for (let coluna = 0; coluna < 4; coluna += 1) {
    if ((linha + coluna) % 2) XADREZ.push(<rect key={`${linha}-${coluna}`} x={coluna * 25} y={linha * 30} width="25" height="30" />);
  }
}

export const PADROES = {
  liso: null,
  listras: [8, 32, 56, 80].map((x) => <rect key={x} x={x} width="12" height="120" />),
  faixa_diagonal: <polygon points="-10,22 22,-10 112,98 80,130" />,
  metade: <rect x="50" width="50" height="120" />,
  cruz: <><rect x="40" width="20" height="120" /><rect y="48" width="100" height="20" /></>,
  xadrez: XADREZ,
  faixa_horizontal: <rect y="47" width="100" height="24" />,
  chevron: <polygon points="0,32 50,70 100,32 100,54 50,92 0,54" />,
};

const CORES_FIXAS = { branco: '#FFFFFF', preto: '#0A0E1A' };

/** Cor livre (#RRGGBB) ou um dos nomes antigos, que dependem das cores do clube. */
export function corDoSimbolo(clube, escudo) {
  const cor = escudo.cor_simbolo;
  if (cor?.startsWith('#')) return cor;
  return CORES_FIXAS[cor] ?? (cor === 'primaria' ? clube.cor_primaria : clube.cor_secundaria);
}

/**
 * Escudo do clube. `escudo` substitui o do clube (prévia do editor). O símbolo é uma imagem branca com fundo
 * transparente, usada como máscara: assim ele aparece na cor escolhida.
 */
// Lado do símbolo no escudo (100 x 120), sempre centrado no mesmo ponto
export const TAMANHOS_SIMBOLO = { menor: 42, atual: 52, maior: 62 };

export function Escudo({ clube, escudo = clube.escudo, tamanho, titulo }) {
  const base = useId().replace(/[^a-zA-Z0-9]/g, '');
  const forma = FORMAS[escudo?.forma] ?? FORMAS.classico;
  const simbolo = escudo?.simbolo && escudo.simbolo !== 'nenhum' ? escudo.simbolo : null;
  const lado = TAMANHOS_SIMBOLO[escudo?.tamanho_simbolo] ?? TAMANHOS_SIMBOLO.atual;
  return (
    <svg className={tamanho ? `escudo escudo-${tamanho}` : 'escudo'} viewBox="0 0 100 120" role={titulo ? 'img' : undefined}
      aria-label={titulo} aria-hidden={titulo ? undefined : true}>
      <defs>
        <clipPath id={`${base}f`}><path d={forma} /></clipPath>
        {simbolo && (
          <mask id={`${base}s`} maskUnits="userSpaceOnUse" x="0" y="0" width="100" height="120">
            <image href={arte(`escudo/simbolos/${simbolo}.png`)} x={50 - lado / 2} y={58 - lado / 2} width={lado} height={lado} />
          </mask>
        )}
      </defs>
      <g clipPath={`url(#${base}f)`}>
        <rect width="100" height="120" fill={clube.cor_primaria} />
        <g fill={clube.cor_secundaria}>{PADROES[escudo?.padrao] ?? null}</g>
        {simbolo && <rect width="100" height="120" fill={corDoSimbolo(clube, escudo)} mask={`url(#${base}s)`} />}
      </g>
      <path d={forma} fill="none" stroke="#0A0E1A" strokeWidth="5" />
      <path d={forma} fill="none" stroke="#FFFFFF" strokeOpacity=".35" strokeWidth="1.5" />
    </svg>
  );
}
