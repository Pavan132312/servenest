import assert from 'node:assert/strict';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { createServer } from 'vite';

globalThis.window = { location: { search: '' } };
const vite = await createServer({
  configFile: 'vite.config.js',
  appType: 'custom',
  server: { middlewareMode: true },
});

try {
  const { AuthPage } = await vite.ssrLoadModule('/src/ui.jsx');
  const customerLogin = renderToStaticMarkup(React.createElement(AuthPage, { initialRole: 'user' }));
  const workerLogin = renderToStaticMarkup(React.createElement(AuthPage, { initialRole: 'worker' }));

  assert.match(customerLogin, /Customer/);
  assert.match(customerLogin, /Professional/);
  assert.match(customerLogin, /name="email"/);
  assert.match(customerLogin, /name="password"/);
  assert.doesNotMatch(customerLogin, /name="service"/);

  assert.match(workerLogin, /Customer/);
  assert.match(workerLogin, /Professional/);
  assert.match(workerLogin, /name="email"/);
  assert.match(workerLogin, /name="password"/);
  assert.doesNotMatch(workerLogin, /name="service"/);

  globalThis.window.location.search = '?mode=register';
  const customerRegister = renderToStaticMarkup(React.createElement(AuthPage, { initialRole: 'user' }));
  const workerRegister = renderToStaticMarkup(React.createElement(AuthPage, { initialRole: 'worker' }));

  assert.match(customerRegister, /name="address"/);
  assert.doesNotMatch(customerRegister, /name="service"/);
  assert.match(workerRegister, /name="service"/);
  assert.match(workerRegister, /name="experience"/);
  assert.match(workerRegister, /name="rate"/);
  assert.doesNotMatch(workerRegister, /name="address"/);

  console.log('Customer and professional login/registration forms passed.');
} finally {
  await vite.close();
}
