import { create } from 'zustand'

export const useStudio = create<{
  projectId: string | null; theme: 'light' | 'dark'; language: 'ru' | 'en';
  unsaved: boolean; setUnsaved: (unsaved: boolean) => void;
  selectProject: (id: string | null) => void; toggleTheme: () => void; toggleLanguage: () => void
}>((set, get) => ({
  unsaved: false,
  setUnsaved: (unsaved) => set({ unsaved }),
  projectId: location.hash.slice(1) || null,
  theme: window.localStorage.getItem('lps-theme') === 'dark' ? 'dark' : 'light',
  language: window.localStorage.getItem('lps-language') === 'en' ? 'en' : 'ru',
  selectProject: (id) => {
    if (get().projectId === id) return
    if (get().unsaved && !window.confirm(get().language === 'ru' ? 'Покинуть проект без сохранения правок?' : 'Leave this project without saving your changes?')) return
    history.replaceState(null, '', id ? `#${id}` : location.pathname); set({ projectId: id, unsaved: false })
  },
  toggleTheme: () => set((state) => { const theme = state.theme === 'light' ? 'dark' : 'light'; window.localStorage.setItem('lps-theme', theme); return { theme } }),
  toggleLanguage: () => set((state) => { const language = state.language === 'ru' ? 'en' : 'ru'; window.localStorage.setItem('lps-language', language); return { language } }),
}))
