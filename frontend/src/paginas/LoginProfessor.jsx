import { useNavigate } from 'react-router-dom';
import { api } from '../api.js';
import { Campo, Erro, Pagina, useAcao } from '../componentes.jsx';
import { t } from '../i18n/index.js';

export default function LoginProfessor() {
  const navegar = useNavigate();
  const { ocupado, erro, executar } = useAcao();
  const enviar = (evento) => {
    evento.preventDefault();
    const dados = Object.fromEntries(new FormData(evento.currentTarget));
    executar(async () => {
      await api('POST', 'professor/login', dados);
      navegar('/professor');
    });
  };
  return (
    <Pagina fundo="estudio">
      <form className="painel estreito" onSubmit={enviar}>
        <h1>{t('login_professor.titulo')}</h1>
        <Campo name="email" type="email" rotulo={t('login_professor.email')} autoComplete="username" autoFocus />
        <Campo name="senha" type="password" rotulo={t('login_professor.senha')} autoComplete="current-password" />
        <Erro>{erro}</Erro>
        <button disabled={ocupado}>{t('login_professor.enviar')}</button>
      </form>
    </Pagina>
  );
}
