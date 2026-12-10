const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const dir = __dirname;
const theme = JSON.parse(fs.readFileSync(path.join(dir,'../theme.json'),'utf8'));
const model = fs.readFileSync(path.join(dir,'model.js'),'utf8')
  .replace('/* THEME */ {}', JSON.stringify(theme));
const data = vm.runInNewContext(model+'\n({ W,H,colors,screens,wireframeKeys })');
const screens = Object.values(data.screens);
for (const screen of screens) {
  for (const node of screen.nodes) {
    if (node.target && !data.screens[node.target]) throw Error(screen.id+' → '+node.target);
    if (node.x<0||node.y<0||node.x+(node.w||0)>data.W||node.y+(node.h||node.size)>data.H)
      throw Error(screen.id+' has an element outside the artboard: '+JSON.stringify(node));
  }
}
fs.writeFileSync(path.join(dir,'code.js'),model+'\n'+fs.readFileSync(path.join(dir,'figma.js'),'utf8'));

const encode = value => String(value).replace(/[&<>"']/g,char=>({
  '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'
})[char]);
const color = value => theme[value]||value;
const svg = screen => {
  const art = screen.nodes.map(n => n.type==='text'
    ? `<text x="${n.x}" y="${n.y+n.size*.92}" fill="${color(n.fill)}" font-size="${n.size}" font-weight="${n.weight==='Bold'?700:400}">${encode(n.value)}</text>`
    : `<rect x="${n.x}" y="${n.y}" width="${n.w}" height="${n.h}" rx="${n.r}" fill="${color(n.fill)}"${n.stroke?` stroke="${color(n.stroke)}"`:''}/>`);
  const links = screen.nodes.filter(n=>n.target).map(n=>{
    const related = screen.nodes.find(t=>t.type==='text'&&t.x>=n.x&&t.x<n.x+n.w&&t.y>=n.y&&t.y<n.y+n.h);
    const title = encode(related?.value||data.screens[n.target].title);
    return `<a href="#${n.target}" aria-label="${title}"><title>${title}</title><rect x="${n.x}" y="${n.y}" width="${n.w}" height="${n.h}" rx="${n.r}" fill="transparent"/></a>`;
  });
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${data.W}" height="${data.H}" viewBox="0 0 ${data.W} ${data.H}" role="group" aria-label="${encode(screen.title)}">${art.join('')}${links.join('')}</svg>`;
};
const templates=screens.map(s=>`<template id="${s.id}">${svg(s)}</template>`).join('\n');
fs.writeFileSync(path.join(dir,'preview.html'),`<!doctype html>
<html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Спорткомплекс МГТУ · Прототип</title>
<style>body{margin:0;background:#d9e3e3;font-family:Inter,Arial,sans-serif}
main{width:min(1200px,100vw);margin:auto}svg{display:block;width:100%;height:auto}a:hover rect,a:focus-visible rect{stroke:#007468;stroke-width:2}</style>
<main id="stage"></main>${templates}<script>
const stage=document.getElementById('stage');
function render(){const frame=document.getElementById(location.hash.slice(1))||document.getElementById('login');stage.replaceChildren(frame.content.cloneNode(true));}
window.addEventListener('hashchange',render);render();
</script></html>`);
if (process.argv[2]) {
  fs.mkdirSync(process.argv[2],{recursive:true});
  for (const screen of screens) fs.writeFileSync(path.join(process.argv[2],screen.id+'.svg'),svg(screen));
  fs.writeFileSync(path.join(process.argv[2],'screens.json'),JSON.stringify(screens.map(s=>[s.id,s.title,s.description])));
}
console.log(`${screens.length} экранов · ${screens.reduce((sum,s)=>sum+s.nodes.filter(n=>n.target).length,0)} переходов`);
