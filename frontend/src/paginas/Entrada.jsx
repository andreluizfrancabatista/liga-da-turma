import { Link, useNavigate } from 'react-router-dom';
import { api } from '../api.js';
import { Campo, CampoPin, Erro, Pagina, useAcao } from '../componentes.jsx';
import { t } from '../i18n/index.js';

const LEGAL = `${import.meta.env.BASE_URL}legal`;

function CampoCodigo() {
  return <Campo name="codigo" rotulo={t('entrar.codigo')} className="codigo-entrada" autoComplete="off" autoCapitalize="characters" maxLength={12} autoFocus />;
}

export function EntrarNaLiga() {
  const navegar = useNavigate();
  const { ocupado, erro, setErro, executar } = useAcao();
  const enviar = (evento) => {
    evento.preventDefault();
    const { pin2, ...dados } = Object.fromEntries(new FormData(evento.currentTarget));
    if (dados.pin !== pin2) return setErro(t('entrar.pin_diferente'));
    executar(async () => {
      await api('POST', 'entrar', dados);
      navegar('/clube');
    });
  };
  return (
    <Pagina>
      <form className="painel estreito" onSubmit={enviar}>
        <h1>{t('entrar.titulo')}</h1>
        <CampoCodigo />
        <Campo name="nome_clube" rotulo={t('entrar.clube')} ajuda={t('entrar.clube_ajuda')} minLength={3} maxLength={30} autoComplete="off" />
        <Campo name="nome_aluno" rotulo={t('entrar.nome')} ajuda={t('entrar.nome_ajuda')} minLength={3} maxLength={100} autoComplete="name" />
        <CampoPin name="pin" rotulo={t('entrar.pin')} ajuda={t('entrar.pin_ajuda')} autoComplete="new-password" />
        <CampoPin name="pin2" rotulo={t('entrar.pin_repetir')} autoComplete="new-password" />
        <Erro>{erro}</Erro>
        <p className="consentimento">
          {t('privacidade.concordo_1')} <a href={`${LEGAL}/termos.html`} target="_blank" rel="noreferrer">{t('privacidade.termos')}</a>{' '}
          {t('privacidade.concordo_2')} <a href={`${LEGAL}/privacidade.html`} target="_blank" rel="noreferrer">{t('privacidade.politica')}</a>
          {t('privacidade.concordo_3')}
        </p>
        <button disabled={ocupado}>{t('entrar.enviar')}</button>
        <p><Link to="/voltar">{t('entrar.ja_tenho')}</Link></p>
      </form>
    </Pagina>
  );
}

export function LoginAluno() {
  const navegar = useNavigate();
  const { ocupado, erro, executar } = useAcao();
  const enviar = (evento) => {
    evento.preventDefault();
    const dados = Object.fromEntries(new FormData(evento.currentTarget));
    executar(async () => {
      await api('POST', 'aluno/login', dados);
      navegar('/clube');
    });
  };
  return (
    <Pagina>
      <form className="painel estreito" onSubmit={enviar}>
        <h1>{t('login_aluno.titulo')}</h1>
        <CampoCodigo />
        <Campo name="nome_clube" rotulo={t('entrar.clube')} maxLength={40} autoComplete="username" />
        <CampoPin name="pin" rotulo={t('entrar.pin')} autoComplete="current-password" />
        <Erro>{erro}</Erro>
        <button disabled={ocupado}>{t('login_aluno.enviar')}</button>
        <p><small>{t('login_aluno.esqueci')}</small></p>
        <p><Link to="/entrar">{t('login_aluno.novo')}</Link></p>
      </form>
    </Pagina>
  );
}
