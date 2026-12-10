const W = 1200, H = 720;
const colors = {"nav":"#122735","navActive":"#254756","navText":"#D2E0E5","bg":"#F1F5F5","surface":"#FFFFFF","ink":"#142F3D","muted":"#496572","line":"#D2E0E3","accent":"#007468","soft":"#E0F2EC","error":"#AA2C33","errorBg":"#FBE9EB","pending":"#8A4800","pendingBg":"#FFF0D7","stripe":"#F6F9F9"};
const screens = {};
let screen;
const box = (x,y,w,h,fill,stroke=null,r=0,target=null,kind=null) =>
  screen.nodes.push({type:'box', x,y,w,h,fill,stroke,r,target,kind});
const text = (x,y,value,size=14,fill='ink',weight='Regular') =>
  screen.nodes.push({type:'text',x,y,value,size,fill,weight});
function start(id, title, description) {
  screen = screens[id] = {id, title, description, nodes:[]};
  box(0,0,W,H,'bg');
}
function button(x,y,w,label,to,primary=false) {
  box(x,y,w,40,primary?'accent':'surface',primary?null:'line',6,to,primary?'primary':'secondary');
  text(x+13,y+11,label,14,primary?'surface':'ink','Bold');
}
function field(x,y,w,label,value,to=null,error=false) {
  text(x,y,label,13,'muted','Bold');
  box(x,y+24,w,40,'surface',error?'error':'line',6,to,error?'fieldError':'field');
  text(x+12,y+35,value,14,value.startsWith('Выберите') || value.startsWith('Введите')?'muted':'ink');
}
function toast(message,error=false,y=628) {
  box(256,y,906,44,error?'errorBg':'soft',null,6);
  text(270,y+13,message,14,error?'error':'accent','Bold');
}
const nav = {
  student: [['Главная','student'],['Секции','sections'],['Мои записи','mine']],
  staff: [['Главная','staff'],['Секции','staffSections'],['Журнал записей','queue'],
          ['Загрузка секций','load'],['SQL-запросы','sql'],['Импорт и экспорт','transfer']]
};
function frame(id,title,description,role,active,phase='') {
  start(id,title,description);
  box(0,0,220,H,'nav');
  box(18,24,37,37,'accent',null,9);
  text(26,33,'СМ',15,'surface','Bold');
  text(65,24,'Спорткомплекс',16,'surface','Bold');
  text(65,46,'МГТУ им. Баумана',11,'navText');
  box(18,78,184,1,'navActive');
  text(22,97,role==='student'?'СТУДЕНТ':'СОТРУДНИК СПОРТКОМПЛЕКСА',10,'navText','Bold');
  nav[role].forEach(([label,to],i)=>{
    const y=125+i*47;
    box(10,y,200,40,label===active?'navActive':'nav',null,6,to+phase);
    text(22,y+11,label,14,'surface',label===active?'Bold':'Regular');
  });
  box(10,660,200,40,'navActive',null,6,'login'+phase);
  text(22,671,'Сменить роль',14,'surface','Bold');
  text(256,28,role==='student'?'Личный кабинет  /  Анна Орлова':'Рабочее место сотрудника',12,'muted');
  text(256,54,title,31,'ink','Bold');
  text(256,102,description,14,'muted');
  box(256,135,906,1,'line');
}
function badge(x,y,value) {
  const pending=value==='На рассмотрении', cancelled=value==='Отменена';
  box(x,y,146,26,pending?'pendingBg':cancelled?'stripe':'soft',null,13);
  text(x+10,y+5,value,12,pending?'pending':cancelled?'muted':'accent','Bold');
}
function table(y,columns,widths,rows,rowTargets=[]) {
  const x=256,w=906;
  box(x,y,w,46+(rows.length||1)*48,'surface','line',8,null,'table');
  box(x+1,y+1,w-2,44,'soft');
  let dx=x+12;
  columns.forEach((col,i)=>{text(dx,y+14,col,13,'ink','Bold'); dx+=widths[i];});
  rows.forEach((row,i)=>{
    const yy=y+46+i*48;
    box(x+1,yy,w-2,47,i%2?'stripe':'surface',null,0,rowTargets[i]);
    box(x+1,yy,w-2,1,'line');
    let xx=x+12;
    row.forEach((cell,j)=>{
      if (['На рассмотрении','Подтверждена','Отменена'].includes(cell)) badge(xx,yy+11,cell);
      else text(xx,yy+15,cell,14,rowTargets[i]&&j===0?'accent':'ink',rowTargets[i]&&j===0?'Bold':'Regular');
      xx+=widths[j];
    });
  });
  if (!rows.length) text(x+12,y+61,'Ничего не найдено. Измените условия или нажмите «Сбросить».',14,'muted');
}
const sectionRows = [
  ['1','Плавание','Иванов И. И.','20'],['2','Тренажерный зал','Петров П. П.','15'],
  ['3','Дзюдо','Сидоров С. С.','10'],['4','Бокс','Кличко В. В.','12']
];
const original = [
  ['2','Иванов','Плавание','2026-12-10','Подтверждена'],
  ['1','Пронин','Тренажерный зал','2026-12-10','Подтверждена']
];
const dateLabel='2026-12-10';
const sectionsCols=['№','Секция','Тренер','Мест'];
const bookingCols=['№','Студент','Секция','Дата','Статус'];
const bookingWidths=[65,210,212,150,242];
const stages={
  '':{student:'Нет заявок',state:null,job:'0 на рассмотрении'},
  P:{student:'Заявка на рассмотрении',state:'На рассмотрении',job:'1 на рассмотрении'},
  C:{student:'Запись подтверждена',state:'Подтверждена',job:'0 на рассмотрении'},
  X:{student:'Запись отменена',state:'Отменена',job:'0 на рассмотрении'}
};
const rowFor=state=>['3','Анна Орлова','Плавание',dateLabel,state];

for (const [phase,stage] of Object.entries(stages)) {
  start('login'+phase,'Вход в систему','Демонстрационный выбор роли');
  box(0,0,430,H,'nav');
  box(36,38,46,46,'accent',null,10);
  text(45,50,'СМ',19,'surface','Bold');
  text(36,116,'Спорткомплекс',37,'surface','Bold');
  text(36,165,'МГТУ им. Баумана',24,'navText');
  box(36,226,356,1,'navActive');
  text(36,253,'Секции · Записи · Загрузка',16,'navText');
  text(490,122,'Вход в систему',34,'ink','Bold');
  text(490,176,'Выберите свою роль',16,'muted');
  box(490,231,600,136,'surface','line',10);
  text(510,249,'Студент',19,'ink','Bold');
  text(510,280,'Выбор секции и отслеживание заявки',14,'muted');
  button(510,311,200,'Войти как студент','student'+phase,true);
  box(490,386,600,136,'surface','line',10);
  text(510,404,'Сотрудник спорткомплекса',19,'ink','Bold');
  text(510,435,'Обработка заявок и анализ загрузки секций',14,'muted');
  button(510,466,224,'Войти как сотрудник','staff'+phase);

  frame('student'+phase,'Главная','Личный кабинет студента','student','Главная',phase);
  box(256,160,590,202,'surface','line',10);
  text(276,183,'Запись на секцию',21,'ink','Bold');
  text(276,230,stage.student,15,'muted');
  if (!phase) button(276,285,198,'Записаться на секцию','form',true);
  button(phase?276:488,285,148,'Мои записи','mine'+phase,!!phase);

  frame('sections'+phase,'Секции','Спортивные секции и вместимость групп','student','Секции',phase);
  if (!phase) button(256,157,196,'Записаться на секцию','form',true);
  table(218,sectionsCols,[65,290,300,220],sectionRows);
  frame('mine'+phase,'Мои записи','Выберите номер, чтобы открыть карточку','student','Мои записи',phase);
  if (!phase) button(256,157,176,'Записаться на секцию','form',true);
  table(218,bookingCols,bookingWidths,phase?[rowFor(stage.state)]:[],phase?['studentCard'+phase]:[]);
  if (phase) {
    frame('studentCard'+phase,'Карточка записи','Мои записи  /  Запись №3','student','Мои записи',phase);
    bookingDetails(stage.state);
    button(256,483,156,'К списку записей','mine'+phase);
    if (phase==='C') button(428,483,240,'Посмотреть подтверждение','document',true);
    if (phase==='P') toast('Заявка отправлена. Сотрудник спорткомплекса рассмотрит её.');
    if (phase==='X') toast('Запись отменена сотрудником.');
  }

  frame('staff'+phase,'Главная','Рабочее место сотрудника спорткомплекса','staff','Главная',phase);
  stat(256,162,'Заявки',stage.job);
  stat(561,162,'Подтверждено',phase==='C'?'3 записи':'2 записи');
  stat(866,162,'Секции','4 секции');
  button(256,304,170,'Журнал записей','queue'+phase,true);
  button(442,304,173,'Загрузка секций','load'+phase);

  frame('staffSections'+phase,'Секции','Просмотр справочника спортивных секций','staff','Секции',phase);
  table(160,sectionsCols,[65,290,300,220],sectionRows);

  queue('queue'+phase,phase,stage,[]);
  if (phase==='P') {
    queue('filterOne','P',stage,['section']);
    queue('filterBoth','P',stage,['section','status']);
    queue('filterEmpty','P',stage,['section','cancelled']);
    queue('search','P',stage,['search']);
  }
  if (phase) {
    frame('staffCard'+phase,'Карточка записи','Журнал записей  /  Запись №3','staff','Журнал записей',phase);
    bookingDetails(stage.state);
    button(256,483,150,'К журналу','queue'+phase);
    if (phase==='P') button(422,483,177,'Изменить запись','edit',true);
    if (phase==='C') {
      button(422,483,165,'Отменить запись','cancel',false);
      button(603,483,173,'Загрузка секций','loadC',true);
    }
    if (phase==='C') toast('Изменения сохранены. Студент видит подтверждение.');
    if (phase==='X') toast('Запись отменена, место освобождено.');
  }

  frame('load'+phase,'Загрузка секций','Сколько мест осталось на выбранную дату','staff','Загрузка секций',phase);
  field(256,156,260,'Дата занятия',dateLabel);
  const swimming=phase==='C'?2:1, total=swimming+1;
  stat(256,238,'Мест всего','57');
  stat(561,238,'Подтверждено',String(total));
  stat(866,238,'Свободно',String(57-total));
  table(362,['Секция','Мест','Подтверждено','Свободно'],[310,160,200,220],[
    ['Бокс','12','0','12'],['Дзюдо','10','0','10'],['Плавание','20',String(swimming),String(20-swimming)],
    ['Тренажерный зал','15','1','14']]);
  text(256,621,`Наименьший остаток — в тренажерном зале: 14 из 15 мест.`,14,'muted');

  for (const flavor of ['sql','sqlResult','sqlPresetResult','sqlClear','sqlReady','sqlError']) {
    frame(flavor+phase,'SQL-запросы','Один оператор SQLite за запуск','staff','SQL-запросы',phase);
    const cleared=flavor==='sqlClear', preset=['sqlReady','sqlPresetResult'].includes(flavor);
    field(256,153,334,'Готовые запросы',preset?'Секции с вместимостью > 12  ▾':'Все секции  ▾','sqlReady'+phase);
    box(256,239,906,104,'surface','line',8,cleared?'sqlError'+phase:null);
    if (!cleared) text(271,254,preset?'SELECT * FROM sections WHERE max_capacity > 12;':
      flavor==='sqlError'?'SELECT * FROM section;':'SELECT * FROM sections ORDER BY name;',16);
    else text(271,254,'Введите SQL-запрос',14,'muted');
    button(256,359,146,'Выполнить',flavor==='sqlError'||cleared?'sqlError'+phase:(preset?'sqlPresetResult':'sqlResult')+phase,true);
    button(416,359,128,'Очистить','sqlClear'+phase);
    if (flavor==='sqlResult'||flavor==='sqlPresetResult') table(416,sectionsCols,[65,290,300,220],
      preset?[sectionRows[0],sectionRows[1]]:[sectionRows[3],sectionRows[2],sectionRows[0],sectionRows[1]]);
    else if (flavor==='sqlError') toast('Ошибка SQL: таблица section не найдена. Выберите готовый запрос «Все секции».',true);
    else text(256,429,'Результат запроса появится здесь',14,'muted');
  }

  for (const flavor of ['transfer','transferJSON','importFile','badFile','exportFile','importOK','exportOK','importError']) {
    frame(flavor+phase,'Импорт и экспорт','Обмен строками таблиц в CSV или JSON','staff','Импорт и экспорт',phase);
    const importing=['importFile','badFile','importOK','importError'].includes(flavor);
    const exporting=['exportFile','exportOK'].includes(flavor);
    const json=flavor==='transferJSON'||exporting;
    const filename=flavor==='badFile'||flavor==='importError'?'секция_ошибка.csv':
      importing?'дополнительные_секции.csv':exporting?'sections.json':'Файл не выбран';
    field(256,158,330,'Таблица','Секции');
    field(256,244,330,'Формат',json?'JSON  ▾':'CSV  ▾',json?'transfer'+phase:'transferJSON'+phase);
    field(256,330,530,'Файл',filename,flavor==='importFile'?'badFile'+phase:null);
    button(256,422,169,importing?'Импортировать':'Выбрать для импорта',
      (flavor==='badFile'?'importError':importing?'importOK':'importFile')+phase,true);
    button(441,422,178,exporting?'Сохранить экспорт':'Выбрать для экспорта',
      (exporting?'exportOK':'exportFile')+phase);
    if (flavor==='importFile') text(256,483,'Нажмите на имя файла, чтобы выбрать пример с ошибкой.',13,'muted');
    if (flavor==='importOK') toast('Импортировано 0 строк. CSV содержит заголовок; справочник без изменений.');
    if (flavor==='exportOK') toast('Экспортировано 4 строки. Файл sections.json сохранён.');
    if (flavor==='importError') toast('Импорт отменён. Колонка max_capacity отсутствует. Выберите исправленный CSV.',true);
  }
}

function stat(x,y,label,value) {
  box(x,y,296,105,'surface','line',8);
  text(x+16,y+15,label,13,'muted','Bold');
  text(x+16,y+46,value,25,'ink','Bold');
}

function bookingDetails(status) {
  box(256,158,736,298,'surface','line',8);
  text(276,179,'Запись №3',21,'ink','Bold');
  badge(822,177,status);
  [['Студент','Анна Орлова'],['Секция','Плавание'],['Тренер','Иванов И. И.'],
   ['Дата занятия',dateLabel]].forEach(([label,value],i)=>{
      const y=222+i*47;
      box(276,y,694,1,'line');
      text(276,y+14,label,14,'muted');
      text(496,y+14,value,14,'ink','Bold');
   });
  text(276,421,'История: заявка отправлена'+(status==='Подтверждена'?' → подтверждена сотрудником':
      status==='Отменена'?' → подтверждена → отменена сотрудником':''),13,'muted');
}

function queue(id,phase,stage,filters) {
  frame(id,'Журнал записей','Поиск по номеру, имени студента или секции','staff','Журнал записей',phase);
  const section=filters.includes('section'), filtered=filters.includes('status'),
    empty=filters.includes('cancelled'), searched=filters.includes('search'), sorted=filters.includes('sort');
  const interactive=phase==='P';
  field(256,159,230,'Поиск',searched?'Анна Орлова':'Введите имя',interactive?'search':null);
  field(500,159,194,'Секция',section?'Плавание  ▾':'Все секции  ▾',interactive?'filterOne':null);
  field(709,159,194,'Статус',empty?'Отменена  ▾':filtered?'На рассмотрении  ▾':'Все статусы  ▾',
    interactive?(filtered?'filterEmpty':'filterBoth'):null);
  button(918,183,120,'Сбросить','queue'+phase);
  const rows=empty?[]:filtered||searched?[rowFor(stage.state)]:section?(sorted?[original[0],rowFor(stage.state)]:[rowFor(stage.state),original[0]]):
    stage.state?[rowFor(stage.state),...original]:original;
  if (interactive && section && !filtered && !empty) {
    button(256,238,133,sorted?'Номер ↑':'Номер ↓',sorted?'filterOne':'queueSorted');
  }
  table(291,bookingCols,bookingWidths,rows,rows.map(r=>r[0]==='3'?'staffCard'+phase:null));
  text(section&&!filtered&&!empty?406:256,246,empty?'0 записей':`Показано: ${rows.length} из ${stage.state?3:2}`,13,'muted');
}
queue('queueSorted','P',stages.P,['section','sort']);

for (const mode of ['form','formError','formSection','formInvalid','formCorrect']) {
  frame(mode,'Новая запись','Поля со звёздочкой обязательны','student','Секции');
  const invalid=mode==='formInvalid', fixed=mode==='formCorrect';
  field(256,166,465,'ФИО студента *','Анна Орлова');
  field(256,252,465,'Секция *',mode==='form'||mode==='formError'?'Выберите секцию  ▾':'Плавание  ▾',
    'formSection',mode==='formError');
  field(256,338,465,'Дата занятия * · ГГГГ-ММ-ДД',fixed?dateLabel:mode==='formSection'||invalid?'2026-02-30':'Введите дату',
    'formCorrect',invalid||mode==='formError');
  button(256,442,175,'Отправить заявку',fixed?'studentCardP':mode==='formSection'||invalid?'formInvalid':'formError',true);
  button(447,442,114,'Отмена','sections');
  if (mode==='formError') toast('Выберите секцию и заполните дату занятия.',true);
  if (invalid) {
    button(256,505,183,'Исправить дату','formCorrect');
    toast('30 февраля не существует. Введите дату в формате ГГГГ-ММ-ДД.',true);
  }
  if (mode==='formSection') text(256,504,'Введённая дата содержит ошибку. Отправьте форму, чтобы увидеть проверку.',13,'muted');
}
for (const chosen of [false,true]) {
  frame(chosen?'editSelected':'edit','Изменить запись','Запись №3  /  проверка заявки','staff','Журнал записей','P');
  field(256,162,450,'ФИО студента *','Анна Орлова');
  field(256,244,450,'Секция *','Плавание');
  field(256,326,450,'Дата занятия *',dateLabel);
  field(256,408,450,'Статус *',chosen?'Подтверждена  ▾':'На рассмотрении  ▾','editSelected');
  text(747,435,'20 мест · 1 подтверждена · 19 свободно',13,'muted');
  button(256,500,151,'Сохранить',chosen?'staffCardC':'editSelected',true);
  button(423,500,116,'Отмена','staffCardP');
}
frame('cancel','Отмена записи','Журнал записей  /  Запись №3','staff','Журнал записей','C');
bookingDetails('Подтверждена');
box(380,235,650,218,'surface','line',12,null,'modal');
text(406,255,'Отменить запись №3?',23,'ink','Bold');
text(406,312,'Место освободится. Студент увидит статус «Отменена».',15,'muted');
button(406,380,180,'Подтвердить отмену','staffCardX',true);
button(602,380,147,'Назад','staffCardC');

function documentFrame(id, title, description) {
  frame(id,title,description,'student','Мои записи','C');
}
documentFrame('document','Подтверждение записи','Предпросмотр документа · PDF');
box(256,156,672,430,'surface','line',8);
text(284,186,'СПОРТКОМПЛЕКС МГТУ ИМ. Н. Э. БАУМАНА',12,'muted','Bold');
text(284,236,'Подтверждение записи №3',26,'ink','Bold');
box(284,284,616,1,'line');
[['Студент','Анна Орлова'],['Секция','Плавание'],['Тренер','Иванов И. И.'],
 ['Дата занятия', dateLabel],['Статус','Подтверждена']].forEach(([label,value],i)=>{
    text(284,310+i*42,label,14,'muted'); text(506,310+i*42,value,14,'ink','Bold');
 });
button(256,610,142,'Сохранить…','savePDF',true);
button(414,610,130,'К записи','studentCardC');
for (const [id,label,location,name,target] of [
  ['savePDF','Сохранение на диск','Документы  ▾','подтверждение-3.pdf','savedPDF'],
  ['folderPDF','Выбор места сохранения','Загрузки  ▾','подтверждение-3.pdf','namedPDF'],
  ['namedPDF','Имя файла и место','Загрузки  ▾','плавание-орлова.pdf','savedPDF'],
]) {
  documentFrame(id,label,'Параметры файла подтверждения');
  field(256,166,520,'Имя файла',name,'namedPDF');
  field(256,254,520,'Папка',location,'folderPDF');
  field(256,342,520,'Формат','PDF (.pdf)');
  button(256,443,145,'Сохранить',id==='savePDF'?'savedDefault':target,true);
  button(417,443,110,'Отмена','document');
}
for (const [id,path] of [['savedPDF','Загрузки / плавание-орлова.pdf'],['savedDefault','Документы / подтверждение-3.pdf']]) {
  documentFrame(id,'Документ сохранён','Запись №3 · Подтверждение');
  toast('Файл PDF сохранён: '+path,false,175);
  button(256,241,140,'К записи','studentCardC',true);
  button(412,241,184,'Открыть предпросмотр','document');
}

const wireframeKeys=['login','student','sections','form','mineP','staff','queueP','staffCardP','edit','loadC','sql','transfer','document'];
const componentExamples=[
  ['primary','Основная кнопка',164,40,'accent',null,6],
  ['secondary','Вторичная кнопка',164,40,'surface','line',6],
  ['field','Поле ввода',280,40,'surface','line',6],
  ['fieldError','Поле с ошибкой',280,40,'surface','error',6],
  ['table','Таблица',240,106,'surface','line',8],
  ['modal','Диалог подтверждения',240,106,'surface','line',12]
];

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
