import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

export default defineConfig({
  base: '/liga-da-turma/',
  plugins: [react()],
  build: { assetsDir: 'app' },
  server: {
    // Só no desenvolvimento: na VPS quem repassa a API é o Nginx do container
    proxy: { '/liga-da-turma/api': process.env.API_URL || 'http://127.0.0.1:8000' },
  },
});
