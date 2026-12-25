const fs = require('node:fs');
const path = require('node:path');
const { gzipSync } = require('node:zlib');
const folder = __dirname;
const dependencyRoot = process.env.TOUR_NODE_MODULES || 'node_modules';
const dependencies = path.resolve(dependencyRoot);
const esbuild = require(path.join(dependencies, 'esbuild'));
const source = fs.readFileSync(path.join(folder, 'page.html'), 'utf8');
const script = esbuild.buildSync({
  entryPoints: [path.join(folder, 'tour.js')], bundle: true, format: 'iife',
  nodePaths: [dependencies], write: false, minify: true
}).outputFiles[0].text;
const geometry = gzipSync(fs.readFileSync(path.join(folder, 'campus.bin')), {level:9}).toString('base64');
const license = fs.readFileSync(path.join(dependencies, 'three', 'LICENSE'), 'utf8');
fs.writeFileSync(path.join(folder, 'tour.html'), source
  .replace('<!-- MODEL -->', () => '<script id="geometry" type="application/octet-stream">'+geometry+'</script>')
  .replace('<!-- JS -->', () => '<script>/*!\n'+license+'\n*/\n'+script+'</script>'));
