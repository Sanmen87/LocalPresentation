import '@testing-library/jest-dom/vitest'
import { vi } from 'vitest'
// Node 26 exposes a Web Storage getter without a backing file. Supply isolated
// browser storage for component tests rather than using that host getter.
for (const name of ['localStorage', 'sessionStorage']) {
  const values = new Map<string, string>()
  const storage = { getItem: (key: string) => values.get(key) ?? null, setItem: (key: string, value: string) => values.set(key, String(value)), removeItem: (key: string) => values.delete(key), clear: () => values.clear(), key: (index: number) => [...values.keys()][index] ?? null, get length() { return values.size } }
  Object.defineProperty(globalThis, name, { value: storage, configurable: true })
  Object.defineProperty(window, name, { value: storage, configurable: true })
}
globalThis.ResizeObserver = class { observe() {} unobserve() {} disconnect() {} }
Object.defineProperty(window, 'matchMedia', { value: vi.fn().mockImplementation(() => ({ matches: false, addEventListener() {}, removeEventListener() {} })) })
