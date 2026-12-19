import { Arte } from '../arte.jsx';
import { Erro, useDados } from '../componentes.jsx';
import { t } from '../i18n/index.js';

const decimal = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 1 });

function situacao(jogador) {
  if (jogador.fora_por === 0) return t('elenco.apto');
  return jogador.fora_por === 1 ? t('elenco.fora_uma') : t('elenco.fora', { total: jogador.fora_por });
}

export default function Elenco({ versao }) {
  const { dados, erro } = useDados('aluno/elenco', { versao });
  if (!dados) return erro ? <Erro>{erro}</Erro> : <p>{t('geral.carregando')}</p>;
  return (
    <section className="painel">
      <h2>{t('elenco.titulo')}</h2>
      {dados.length === 0 ? <p>{t('elenco.vazio')}</p> : (
        <div className="rolagem">
          <table>
            <thead>
              <tr>
                <th className="numero">{t('elenco.numero')}</th><th>{t('elenco.nome')}</th><th>{t('elenco.posicao')}</th>
                <th className="numero">{t('elenco.idade')}</th><th className="numero">{t('elenco.jogos')}</th>
                <th className="numero">{t('elenco.gols')}</th><th className="numero">{t('elenco.assistencias')}</th>
                <th className="numero">{t('elenco.nota')}</th><th>{t('elenco.situacao')}</th>
              </tr>
            </thead>
            <tbody>
              {dados.map((j) => (
                <tr key={j.id}>
                  <td className="numero">{j.numero}</td><td>{j.nome}</td><td>{t(`elenco.posicoes.${j.posicao}`)}</td>
                  <td className="numero">{j.idade}</td><td className="numero">{j.jogos}</td><td className="numero">{j.gols}</td>
                  <td className="numero">{j.assistencias}</td>
                  <td className="numero">{j.nota_media === null ? '-' : decimal.format(j.nota_media)}</td>
                  <td className={j.fora_por ? 'lesionado' : undefined}>
                    {j.fora_por > 0 && <Arte caminho="icones/lesao.png" largura={128} altura={128} className="icone" />}{situacao(j)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
