import { defineConfig } from '../ant-design-mobile/node_modules/vite/dist/node/index.js'
import { fileURLToPath } from 'node:url'
const repo = fileURLToPath(new URL('../ant-design-mobile/', import.meta.url))
export default defineConfig(({ mode }) => ({
  root: fileURLToPath(new URL('.', import.meta.url)),
  base: '/' + mode + '/',
  resolve: { alias: {
    '@tabs-under-test': fileURLToPath(new URL(mode === 'baseline' ? '../pr-baseline/src/components/tabs/index.ts' : '../ant-design-mobile/src/components/tabs/index.ts', import.meta.url)),
    react: repo + 'node_modules/react',
    'react-dom': repo + 'node_modules/react-dom',
  } },
  build: { outDir: fileURLToPath(new URL('../../outputs/tabs-performance/' + mode, import.meta.url)), emptyOutDir: true },
}))
