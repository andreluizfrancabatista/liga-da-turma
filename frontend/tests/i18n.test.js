import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { test } from 'node:test';
import { t } from '../src/i18n/index.js';

const raiz = new URL('../src/', import.meta.url);
const fontes = readdirSync(raiz, { recursive: true }).filter((f) => /\.jsx?$/.test(f)).map((f) => readFileSync(new URL(f, raiz), 'utf8'));

test('todo texto usado na interface existe em pt-BR.json', () => {
  const chaves = fontes.flatMap((f) => [...f.matchAll(/\bt\('([\w.]+)'/g)].map((m) => m[1]));
  assert.ok(chaves.length > 80);
  assert.deepEqual(chaves.filter((c) => t(c) === c), []);
});

test('troca os valores e mantém marcas sem valor', () => {
  assert.equal(t('alunos.titulo', { total: 0 }), 'Alunos (0)');
  assert.equal(t('alunos.titulo'), 'Alunos ({total})');
});

test('nenhum texto usa travessão', () => {
  assert.doesNotMatch(readFileSync(new URL('i18n/pt-BR.json', raiz), 'utf8'), /[–—]/);
});
