import { t } from '../i18n/index.js';
import { corDoSimbolo, Escudo } from './Escudo.jsx';
import pecas from './pecas.json' with { type: 'json' };

function Pecas({ nome, grupo, opcoes, valor, aoMudar, desenhar }) {
  return (
    <fieldset className="pecas">
      <legend>{t(`escudo.${nome}`)}</legend>
      <div className="grade">
        {opcoes.map((opcao) => (
          <label key={opcao} title={t(`escudo.${grupo}.${opcao}`)}>
            <input type="radio" name={`escudo-${nome}`} value={opcao} checked={valor === opcao} onChange={() => aoMudar(opcao)}
              aria-label={t(`escudo.${grupo}.${opcao}`)} />
            {desenhar(opcao)}
          </label>
        ))}
      </div>
    </fieldset>
  );
}

/**
 * Editor de escudo: forma, padrão e símbolo, nas cores do clube. Sem envio de imagens: as peças são fixas.
 * `clube` traz as cores atuais do formulário; `escudo` e `aoMudar` controlam a escolha.
 */
export default function EditorEscudo({ clube, escudo, aoMudar }) {
  const mudar = (campo) => (valor) => aoMudar({ ...escudo, [campo]: valor });
  return (
    <div className="editor-escudo">
      <div className="previa">
        <Escudo clube={clube} escudo={escudo} tamanho="enorme" titulo={t('escudo.previa', { nome: clube.nome })} />
        <b>{clube.nome}</b>
      </div>
      <div>
        <Pecas nome="forma" grupo="formas" opcoes={pecas.formas} valor={escudo.forma} aoMudar={mudar('forma')}
          desenhar={(forma) => <Escudo clube={clube} escudo={{ ...escudo, forma, simbolo: 'nenhum' }} />} />
        <Pecas nome="padrao" grupo="padroes" opcoes={pecas.padroes} valor={escudo.padrao} aoMudar={mudar('padrao')}
          desenhar={(padrao) => <Escudo clube={clube} escudo={{ ...escudo, padrao, simbolo: 'nenhum' }} />} />
        <Pecas nome="simbolo" grupo="simbolos" opcoes={pecas.simbolos} valor={escudo.simbolo} aoMudar={mudar('simbolo')}
          desenhar={(simbolo) => (simbolo === 'nenhum'
            ? <span className="nenhum">{t('escudo.simbolos.nenhum')}</span>
            : <Escudo clube={clube} escudo={{ ...escudo, simbolo }} />)} />
        {escudo.simbolo !== 'nenhum' && (
          <div className="campo cor-simbolo">
            <label htmlFor="escudo-cor-simbolo">{t('escudo.cor_simbolo')}</label>
            <input id="escudo-cor-simbolo" type="color" value={corDoSimbolo(clube, escudo).toLowerCase()}
              onChange={(evento) => mudar('cor_simbolo')(evento.target.value.toUpperCase())} />
          </div>
        )}
        {escudo.simbolo !== 'nenhum' && (
          <Pecas nome="tamanho_simbolo" grupo="tamanhos" opcoes={['menor', 'atual', 'maior']} valor={escudo.tamanho_simbolo ?? 'atual'}
            aoMudar={mudar('tamanho_simbolo')} desenhar={(tamanho_simbolo) => <Escudo clube={clube} escudo={{ ...escudo, tamanho_simbolo }} />} />
        )}
      </div>
    </div>
  );
}
