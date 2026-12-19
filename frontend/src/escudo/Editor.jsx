import { t } from '../i18n/index.js';
import { Escudo } from './Escudo.jsx';
import pecas from './pecas.json' with { type: 'json' };

const CORES_FIXAS = { branco: '#FFFFFF', preto: '#0A0E1A' };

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
  const corDe = (opcao) => CORES_FIXAS[opcao] ?? (opcao === 'primaria' ? clube.cor_primaria : clube.cor_secundaria);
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
        <Pecas nome="cor_simbolo" grupo="cores" opcoes={pecas.cores_simbolo} valor={escudo.cor_simbolo} aoMudar={mudar('cor_simbolo')}
          desenhar={(cor) => <span className="cor" style={{ background: corDe(cor) }} />} />
      </div>
    </div>
  );
}
