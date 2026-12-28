import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// GitHub Pages sert le projet dans un sous-dossier au nom du dépôt.
export default defineConfig({
  base: '/Analyse_des_voitures_les_plus_vendues_en_France/',
  plugins: [react()],
})
