const fonts = {};
function fill(key) {
  const value = Number.parseInt((colors[key] || key).slice(1),16);
  return [{type:'SOLID',color:{r:(value>>16)/255,g:((value>>8)&255)/255,b:(value&255)/255}}];
}
function label(container, n) {
  const node=figma.createText();
  node.fontName=fonts[n.weight]; node.fontSize=n.size; node.characters=n.value;
  node.fills=fill(n.fill); node.name=n.value;
  container.appendChild(node);
  node.x=n.x; node.y=n.y; return node;
}
function rect(container,n,component) {
  const node=component?component.createInstance():figma.createRectangle();
  container.appendChild(node); node.resize(n.w,n.h);
  if (!component) {
    node.fills=fill(n.fill);
    if (n.stroke) { node.strokes=fill(n.stroke); node.strokeAlign='INSIDE'; }
    node.cornerRadius=n.r;
  }
  node.x=n.x; node.y=n.y; node.name=n.kind||'Подложка'; return node;
}
async function build() {
  for (const style of ['Regular','Bold']) {
    const inter={family:'Inter',style};
    try { await figma.loadFontAsync(inter); fonts[style]=inter; }
    catch (_) { const arial={family:'Arial',style}; await figma.loadFontAsync(arial); fonts[style]=arial; }
  }
  const main=figma.currentPage;
  if (main.children.length) throw Error('Запустите сборку на пустой странице нового файла.');
  main.name='02 · Макеты и прототип';
  const wires=figma.createPage(); wires.name='01 · Каркасы';
  const system=figma.createPage(); system.name='03 · Дизайн-система';
  const guide=figma.createFrame(); system.appendChild(guide);
  guide.name='Цвета, типографика и компоненты'; guide.resize(W,H); guide.fills=fill('bg');
  label(guide,{x:34,y:26,value:'Дизайн-система спорткомплекса',size:32,weight:'Bold',fill:'ink'});
  Object.keys(colors).forEach((key,i)=>{
    const x=34+(i%7)*158, y=92+Math.floor(i/7)*90;
    rect(guide,{x,y,w:138,h:44,fill:key,stroke:'line',r:6});
    label(guide,{x,y:y+50,value:key+'  '+colors[key],size:12,weight:'Regular',fill:'ink'});
  });
  const components={};
  componentExamples.forEach(([key,name,w,h,bg,border,r],i)=>{
    const component=figma.createComponent(); guide.appendChild(component);
    component.x=34+(i%3)*370; component.y=416+Math.floor(i/3)*130;
    component.resize(w,h); component.name=name;
    rect(component,{x:0,y:0,w,h,fill:bg,stroke:border,r});
    components[key]=component;
    label(guide,{x:component.x,y:component.y-24,value:name,size:14,weight:'Bold',fill:'ink'});
  });
  label(guide,{x:34,y:370,value:'Inter · заголовок 31 пт · основной текст 14 пт · подписи 12 пт',size:16,weight:'Regular',fill:'muted'});
  figma.root.insertChild(0,wires);
  const frames={}, links=[];
  // Draw screen layers as editable text, rectangles and component instances.
  function draw(page, data, i, grayscale) {
    const frame=figma.createFrame(); page.appendChild(frame);
    frame.resize(W,H); frame.x=(i%5)*(W+110); frame.y=Math.floor(i/5)*(H+120);
    frame.name=String(i+1).padStart(2,'0')+' · '+data.title+(grayscale?'':' · '+data.id);
    for (const node of data.nodes) {
      if (grayscale && node.type==='text' && node.size<13) continue;
      const grayscaleFill=node.fill==='nav'?'#D6DBDC':node.fill==='bg'?'#F3F4F4':
        node.fill==='surface'?'#FFFFFF':node.type==='text'?'#242A2A':'#DDE0E0';
      const n=grayscale?{...node,fill:grayscaleFill,stroke:node.stroke?'#9DA7A7':null,r:0}:node;
      if (n.type==='text') label(frame,n);
      else {
        const c=components[n.kind];
        rect(frame,n,!grayscale && c && c.width===n.w && c.height===n.h?c:null);
        if (!grayscale && n.target) links.push([frame,n]);
      }
    }
    return frame;
  }
  wireframeKeys.forEach((key,i)=>draw(wires,screens[key],i,true));
  Object.values(screens).forEach((data,i)=>{ frames[data.id]=draw(main,data,i,false); });
  await Promise.all(links.map(async ([parent,n])=>{
    const hit=rect(parent,{...n,fill:'surface',stroke:null,r:0});
    hit.name='Переход → '+screens[n.target].title+' · '+n.target;
    hit.opacity=0;
    await hit.setReactionsAsync([{trigger:{type:'ON_CLICK'},actions:[{
      type:'NODE',destinationId:frames[n.target].id,navigation:'NAVIGATE',
      transition:null,resetScrollPosition:true
    }]}]);
  }));
  main.flowStartingPoints=[{nodeId:frames.login.id,name:'Запись на секцию · общий сценарий'}];
  await figma.setCurrentPageAsync(main);
  main.selection=[frames.login];
  figma.viewport.scrollAndZoomIntoView([frames.login]);
  figma.closePlugin('Готово: '+Object.keys(screens).length+' экранов, '+links.length+' переходов.');
}
build().catch(e=>{ console.error(e); figma.closePlugin('Ошибка сборки: '+e.message); });
