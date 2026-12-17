import { build } from 'esbuild'
import { mkdir, copyFile } from 'node:fs/promises'
await mkdir('dist',{recursive:true})
await build({entryPoints:['ui.jsx'], bundle:true, outdir:'dist', minify:true,
  loader:{'.woff2':'file'}, define:{'process.env.NODE_ENV':'"production"'},target:'es2022'})
await copyFile('index.html','dist/index.html')
await copyFile('logo.svg','dist/logo.svg')
await build({entryPoints:['customer.jsx'],bundle:true,outdir:'customer-dist',minify:true,
  loader:{'.woff2':'file'},define:{'process.env.NODE_ENV':'"production"'},target:'es2022'})
await copyFile('customer.html','customer-dist/index.html')
await copyFile('logo.svg','customer-dist/logo.svg')
