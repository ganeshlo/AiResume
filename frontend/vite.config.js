import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'node:path';

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  return {
    plugins: [react()],
    resolve: {
      alias: {
        '@':           path.resolve(__dirname, './src'),
        '@api':        path.resolve(__dirname, './src/api'),
        '@components': path.resolve(__dirname, './src/components'),
        '@features':   path.resolve(__dirname, './src/features'),
        '@hooks':      path.resolve(__dirname, './src/hooks'),
        '@layouts':    path.resolve(__dirname, './src/layouts'),
        '@routes':     path.resolve(__dirname, './src/routes'),
        '@utils':      path.resolve(__dirname, './src/utils'),
        '@styles':     path.resolve(__dirname, './src/styles'),
      },
    },
    server: {
      port: 3000,
      proxy: {
        '/api':   { target: env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true },
        '/media': { target: env.VITE_API_URL || 'http://localhost:8000', changeOrigin: true },
      },
    },
    build: {
      outDir: 'dist',
      sourcemap: mode !== 'production',
      rollupOptions: {
        output: {
          manualChunks: {
            react:   ['react', 'react-dom', 'react-router-dom'],
            bootstrap: ['bootstrap', 'react-bootstrap'],
          },
        },
      },
    },
    test: {
      environment: 'jsdom',
      globals: true,
      setupFiles: './src/test/setup.js',
    },
  };
});
