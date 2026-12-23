import '@fontsource/barlow/latin-400.css';
import '@fontsource/barlow/latin-600.css';
import '@fontsource/barlow-condensed/latin-700.css';
import './estilo.css';
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter, Link, Route, Routes } from 'react-router-dom';
import { Pagina } from './componentes.jsx';
import { t } from './i18n/index.js';
import Clube from './paginas/Clube.jsx';
import { EntrarNaLiga, LoginAluno } from './paginas/Entrada.jsx';
import Inicio from './paginas/Inicio.jsx';
import Liga from './paginas/Liga.jsx';
import Ligas from './paginas/Ligas.jsx';
import LoginProfessor from './paginas/LoginProfessor.jsx';
import Telao from './telao/Telao.jsx';
import TelaoSupercopa from './telao/TelaoSupercopa.jsx';

function Inexistente() {
  return <Pagina><h1>{t('geral.pagina_inexistente')}</h1><Link to="/">{t('geral.voltar')}</Link></Pagina>;
}

createRoot(document.getElementById('raiz')).render(
  <StrictMode>
    <BrowserRouter basename={import.meta.env.BASE_URL}>
      <Routes>
        <Route index element={<Inicio />} />
        <Route path="entrar" element={<EntrarNaLiga />} />
        <Route path="voltar" element={<LoginAluno />} />
        <Route path="clube" element={<Clube />} />
        <Route path="professor" element={<Ligas />} />
        <Route path="professor/login" element={<LoginProfessor />} />
        <Route path="professor/ligas/:id" element={<Liga />} />
        <Route path="professor/ligas/:id/telao" element={<Telao />} />
        <Route path="professor/ligas/:id/supercopa" element={<TelaoSupercopa />} />
        <Route path="*" element={<Inexistente />} />
      </Routes>
    </BrowserRouter>
  </StrictMode>,
);
