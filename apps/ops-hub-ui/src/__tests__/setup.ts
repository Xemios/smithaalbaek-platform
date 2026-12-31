import '@testing-library/jest-dom/vitest';
import { cleanup } from '@testing-library/react';
import { afterEach, beforeEach } from 'vitest';

beforeEach(() => {
  Object.defineProperty(window.navigator, 'language', {
    value: 'da-DK',
    configurable: true,
  });
  window.history.replaceState({}, '', '/');
});

afterEach(() => {
  cleanup();
  window.localStorage.clear();
  window.history.replaceState({}, '', '/');
  document.documentElement.lang = 'da';
});
