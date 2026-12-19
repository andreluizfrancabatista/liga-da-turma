import { Link } from 'react-router-dom';
import { Arte } from '../arte.jsx';
import { Pagina } from '../componentes.jsx';
import { t } from '../i18n/index.js';

export default function Inicio() {
  return (
    <Pagina>
      <div className="vitrine">
        <div>
          <span className="selo"><Arte caminho="marca/logo-emissora.png" largura={512} altura={512} />{t('inicio.selo')}</span>
          <h1 className="chamada">{t('inicio.chamada')}</h1>
        </div>
        <Arte caminho="jogadores/chute.png" largura={800} altura={800} />
      </div>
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
