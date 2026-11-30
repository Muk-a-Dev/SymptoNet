import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// The API runs on :8100; /api is proxied so the app works from one origin.
export default defineConfig({
  plugins: [react()],
  server: { port: 5180, proxy: { '/api': 'http://127.0.0.1:8100' } },
  preview: { port: 5180, proxy: { '/api': 'http://127.0.0.1:8100' } },
});
