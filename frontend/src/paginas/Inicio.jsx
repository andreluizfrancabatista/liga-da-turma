import { Link } from 'react-router-dom';
import { Pagina } from '../componentes.jsx';
import { t } from '../i18n/index.js';

export default function Inicio() {
  return (
    <Pagina>
      <h1 className="chamada">{t('inicio.chamada')}</h1>
      <div className="duas-colunas">
        <section className="painel">
          <h2>{t('inicio.aluno_titulo')}</h2>
          <p>{t('inicio.aluno_texto')}</p>
          <div className="botoes">
            <Link className="botao" to="/entrar">{t('inicio.entrar')}</Link>
            <Link className="botao secundario" to="/voltar">{t('inicio.ja_tenho')}</Link>
          </div>
        </section>
        <section className="painel">
          <h2>{t('inicio.professor_titulo')}</h2>
          <p>{t('inicio.professor_texto')}</p>
          <div className="botoes"><Link className="botao secundario" to="/professor">{t('inicio.professor_entrar')}</Link></div>
        </section>
      </div>
    </Pagina>
  );
}
