import { Link } from 'react-router-dom';
import { Erro, Escudo, useDados } from '../componentes.jsx';
import { numero, t } from '../i18n/index.js';

/** Quem está em cada lado do confronto. O aluno recebe posições na lista; o professor, o id do aluno. */
function indice(participantes, porId) {
  if (!porId) return (i) => (i === null || i === undefined ? null : participantes[i]);
  const mapa = Object.fromEntries(participantes.map((p) => [p.aluno_id, p]));
  return (id) => (id === null || id === undefined ? null : mapa[id]);
}

function Lado({ p, venceu, gols, penaltis, mostrarXp }) {
  if (!p) return <div className="sc-lado sc-folga">{t('supercopa.folga')}</div>;
  return (
    <div className={`sc-lado${venceu ? ' sc-venceu' : ''}${p.voce ? ' sc-voce' : ''}`}>
      <Escudo clube={p} tamanho="medio" />
      <span className="sc-nome">
        <b>{p.clube}</b>
        <small>{p.aluno} · {p.estado}{mostrarXp && ` · ${numero(p.xp)} XP`}</small>
      </span>
      {gols !== undefined && <span className="sc-gols">{gols}{penaltis !== null && penaltis !== undefined && <small> ({penaltis})</small>}</span>}
    </div>
  );
}

export function Confronto({ c, quem, mostrarXp }) {
  const a = quem(c.a);
  const b = quem(c.b);
  if (c.folga) {
    return (
      <div className="sc-confronto">
        <Lado p={a ?? b} venceu mostrarXp={mostrarXp} />
        <small className="sc-detalhe">{t('supercopa.folga_texto')}</small>
      </div>
    );
  }
  return (
    <div className="sc-confronto">
      <Lado p={a} venceu={c.vencedor === c.a} gols={c.gols_a} penaltis={c.penaltis_a} mostrarXp={mostrarXp} />
      <Lado p={b} venceu={c.vencedor === c.b} gols={c.gols_b} penaltis={c.penaltis_b} mostrarXp={mostrarXp} />
      {mostrarXp && c.chance_a !== undefined && (
        <small className="sc-detalhe">{t('supercopa.chance', { valor: numero(Math.round(c.chance_a * 100)) })}</small>
      )}
    </div>
  );
}

/** A chave inteira, fase por fase, e o campeão. */
export function Chave({ sorteio, porId = false, mostrarXp = false }) {
  const quem = indice(sorteio.participantes, porId);
  const campeao = quem(sorteio.campeao);
  if (!sorteio.participantes.length) return <p>{t('supercopa.sem_aprovados')}</p>;
  return (
    <>
      {campeao && (
        <div className="sc-campeao">
          <Escudo clube={campeao} tamanho="grande" />
          <div>
            <small>{t('supercopa.campeao')}</small>
            <b>{campeao.clube}</b>
            <span>{campeao.aluno} · {campeao.estado}</span>
          </div>
        </div>
      )}
      {sorteio.fases.length === 0 && <p>{t('supercopa.um_aprovado')}</p>}
      <div className="sc-chave">
        {sorteio.fases.map((f) => (
          <div key={f.nome} className="sc-fase">
            <h3>{t(`supercopa.fases.${f.nome}`)}</h3>
            {f.confrontos.map((c, i) => <Confronto key={i} c={c} quem={quem} mostrarXp={mostrarXp} />)}
          </div>
        ))}
      </div>
    </>
  );
}

/** Aba Carreira do aluno: aparece depois da homologação. */
export function SupercopaDoAluno({ versao }) {
  const { dados } = useDados('aluno/carreira/supercopa', { versao, intervalo: 60000 });
  if (!dados?.sorteada) return null;
  return (
    <section className="painel">
      <h2>{t('supercopa.titulo')}</h2>
      <p>{t(dados.classificado ? 'supercopa.classificado' : 'supercopa.nao_classificado')}</p>
      <Chave sorteio={dados} />
    </section>
  );
}

/** Para o professor: a prévia (com a nota de agora) antes da homologação; o sorteio e o telão depois. */
export function SupercopaDoProfessor({ liga }) {
  const { dados, erro } = useDados(`ligas/${liga.id}/supercopa`, { intervalo: 30000 });
  if (!dados) return erro ? <Erro>{erro}</Erro> : <p>{t('geral.carregando')}</p>;
  return (
    <section className="painel">
      <h2>{t('supercopa.titulo')}</h2>
      <p>{t('supercopa.regra', { k: numero(dados.k) })}</p>
      {dados.sorteada ? (
        <>
          <Link className="botao" to={`/professor/ligas/${liga.id}/supercopa`}>{t('supercopa.abrir_telao')}</Link>
          <Chave sorteio={dados} porId mostrarXp />
        </>
      ) : (
        <>
          <p>{t('supercopa.previa')}</p>
          {dados.previa.length === 0 ? <p>{t('missoes_prof.sem_carreiras')}</p> : (
            <div className="rolagem">
              <table>
                <thead>
                  <tr><th>{t('alunos.nome')}</th><th>{t('alunos.clube')}</th><th className="numero">{t('supercopa.nota')}</th><th>{t('supercopa.situacao')}</th></tr>
                </thead>
                <tbody>
                  {dados.previa.map((p) => (
                    <tr key={p.aluno_id}>
                      <td>{p.aluno}</td><td><Escudo clube={p} /> {p.clube}</td><td className="numero">{numero(p.xp)}</td>
                      <td>{t(p.aprovado ? 'supercopa.classificaria' : 'supercopa.fora')}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </section>
  );
}
