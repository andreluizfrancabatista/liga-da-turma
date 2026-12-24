import { Arte } from '../arte.jsx';
import { t } from '../i18n/index.js';

const NIVEIS = [['estagiario', 0], ['analista-junior', 20], ['analista', 40], ['cientista', 60], ['cientista-chefe', 90]];
const FAIXAS = [[90, 1], [80, 2], [70, 3], [60, 4], [50, 5], [40, 6], [30, 7], [0, 8]];

function Bloco({ icone, arte, titulo, children }) {
  return (
    <section className="painel como-bloco">
      <h2>
        {icone && <Arte caminho={`icones/${icone}.png`} largura={128} altura={128} className="icone" />}
        {t(`como.${titulo}.titulo`)}
      </h2>
      <div className={arte ? 'com-personagem' : undefined}>
        <div>{children}</div>
        {arte}
      </div>
    </section>
  );
}

function Passo({ icone, numero, chave }) {
  return (
    <li>
      <span className="como-passo-numero">{numero}</span>
      <Arte caminho={`icones/${icone}.png`} largura={128} altura={128} className="icone" />
      <b>{t(`como.missao.${chave}`)}</b>
      <small>{t(`como.missao.${chave}_texto`)}</small>
    </li>
  );
}

/** Explicação curta do jogo, com ilustrações, para o aluno consultar quando quiser. */
export default function ComoFunciona() {
  return (
    <div className="como">
      <Bloco titulo="clube" arte={<Arte caminho="personagens/comentarista-analise.png" largura={600} altura={600} />}>
        <p>{t('como.clube.texto')}</p>
        <p>{t('como.clube.regra')}</p>
      </Bloco>

      <Bloco titulo="missao" icone="tarefa">
        <p>{t('como.missao.texto')}</p>
        <ol className="como-passos">
          <Passo icone="colab" numero={1} chave="tarefas" />
          <Passo icone="relatorio" numero={2} chave="relatorio" />
          <Passo icone="gol" numero={3} chave="rodadas" />
        </ol>
        <p><small>{t('como.missao.prazo')}</small></p>
      </Bloco>

      <Bloco titulo="xp">
        <p>{t('como.xp.texto')}</p>
        <ul className="como-niveis">
          {NIVEIS.map(([id, xp]) => (
            <li key={id} className={id === 'cientista' ? 'aprovacao' : undefined}>
              <Arte caminho={`niveis/${id}.png`} largura={256} altura={256} alt="" />
              <b>{t(`niveis.${id}`)}</b>
              <small>{t('como.xp.a_partir', { xp })}</small>
            </li>
          ))}
        </ul>
        <p><small>{t('como.xp.aprovacao')}</small></p>
      </Bloco>

      <Bloco titulo="tabela">
        <p>{t('como.tabela.texto')}</p>
        <table className="como-faixas">
          <thead><tr><th>{t('como.tabela.aproveitamento')}</th>{FAIXAS.map(([, lugar]) => <th key={lugar} className="numero">{lugar}º</th>)}</tr></thead>
          <tbody><tr><td>{t('como.tabela.minimo')}</td>{FAIXAS.map(([minimo, lugar]) => <td key={lugar} className="numero">{minimo}%</td>)}</tr></tbody>
        </table>
        <div className="como-divisoes" aria-label={t('como.tabela.divisoes')}>
          <span>{t('como.tabela.serie_c')}</span><i aria-hidden="true">→</i>
          <span>{t('como.tabela.serie_b')}</span><i aria-hidden="true">→</i>
          <span className="topo">{t('como.tabela.serie_a')}</span>
        </div>
        <p><small>{t('como.tabela.acesso')}</small></p>
      </Bloco>

      <Bloco titulo="dinheiro">
        <ul className="como-lista">
          <li>{t('como.dinheiro.missao')}</li>
          <li>{t('como.dinheiro.gestao')}</li>
          <li>{t('como.dinheiro.mercado')}</li>
          <li>{t('como.dinheiro.banco')}</li>
        </ul>
        <p><small>{t('como.dinheiro.separados')}</small></p>
      </Bloco>

      <Bloco titulo="fim" arte={<Arte caminho="cenarios/estadio-noite.webp" largura={1920} altura={1080} className="como-foto" />}>
        <p>{t('como.fim.texto')}</p>
        <p>{t('como.fim.supercopa')}</p>
      </Bloco>

      <Bloco titulo="regras">
        <ul className="como-lista">
          <li>{t('como.regras.errar')}</li>
          <li>{t('como.regras.token')}</li>
          <li>{t('como.regras.relatorio')}</li>
          <li>{t('como.regras.ficticio')}</li>
        </ul>
      </Bloco>
    </div>
  );
}
