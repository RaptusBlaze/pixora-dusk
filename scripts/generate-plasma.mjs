// Generate the Pixora Dusk Plasma 6 SVG elements. The desktop style is
// self-contained at runtime. Node is only needed when editing the artwork.
import { mkdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../kde/plasma/desktoptheme/pixora-dusk/', import.meta.url));
const ink = '#191621', deep = '#211e29', plum = '#2d2936', raised = '#403949';
const trim = '#625565', shade = '#3e3546', muted = '#ab947a', sand = '#e3c896';
const cream = '#fff1cd', gold = '#fbb954', bronze = '#cd683d', mint = '#30e1b9';
const blue = '#8fd3ff', ocean = '#365982', denim = '#4d9be6', coral = '#f68181';
const clear = 'none';
const elements = new Map();

function element(id, w, h, paint) {
  if (elements.has(id)) throw new Error('Duplicate element: ' + id);
  // An invisible rectangle fixes KSvg's natural bounds, including transparent
  // pixels. Emit adjacent pixels of a color as a single horizontal run.
  const paths = new Map();
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w;) {
      const color = paint(x, y);
      let end = x + 1;
      while (end < w && paint(end, y) === color) end++;
      if (color !== clear) {
        paths.set(color, (paths.get(color) ?? '') + 'M' + x + ' ' + y + 'h' + (end-x) + 'v1H' + x + 'Z');
      }
      x = end;
    }
  }
  const parts = ['<rect width="'+w+'" height="'+h+'" fill="none"/>'];
  for (const [color, d] of paths) {
    const [fill, opacity] = color.split('/');
    parts.push('<path fill="'+fill+'"' + (opacity ? ' opacity="'+opacity+'"' : '') + ' d="'+d+'"/>');
  }
  elements.set(id, parts.join(''));
}

function save(name, variant = '', category = 'widgets') {
  const dir = root + (variant ? variant + '/' : '') + category;
  mkdirSync(dir, {recursive:true});
  const cols = Math.min(12, elements.size);
  const width = cols * 40, height = 40 * Math.ceil(elements.size / cols);
  let svg = '<svg xmlns="http://www.w3.org/2000/svg" width="'+width+'" height="'+height+'" viewBox="0 0 '+width+' '+height+'">\n';
  let i = 0;
  for (const [id, body] of elements) {
    svg += '  <g id="'+id+'" transform="translate('+40*(i%cols)+' '+40*Math.floor(i/cols)+')">'+body+'</g>\n';
    i++;
  }
  writeFileSync(dir + '/' + name + '.svg', svg + '</svg>\n');
  elements.clear();
}

const hint = (id,w=1,h=1) => element(id,w,h,()=>clear);
const join = (prefix, part) => prefix ? prefix + '-' + part : part;
function margins(prefix, horizontal, vertical = horizontal, kind = 'margin') {
  for (const edge of ['top','bottom','left','right']) {
    const side = edge === 'left' || edge === 'right';
    hint(join(prefix,'hint-'+edge+'-'+kind), side ? horizontal : 1, side ? 1 : vertical);
  }
}

// Cut the drawing into the nine parts used by KSvg.FrameSvg. A tile can
// repeat in the center, while the corners keep their original pixel size.
function frame(prefix, border, paint, tile=2) {
  const total = 2*border + tile;
  const starts = [0,border,border+tile], lengths = [border,tile,border];
  for (const [j,v] of ['top','','bottom'].entries()) {
    for (const [i,h] of ['left','','right'].entries()) {
      element(join(prefix, v+h || 'center'), lengths[i], lengths[j],
        (x,y) => paint(starts[i]+x, starts[j]+y, total));
    }
  }
}

// Stepped corners, optional transparent gutter and one-pixel top/bottom bevel.
function plate(fill, outline, light=fill, dark=fill, cut=2, gap=0) {
  return (x,y,n) => {
    const a = Math.min(x,n-1-x)-gap, b = Math.min(y,n-1-y)-gap;
    if (a<0 || b<0 || a+b<cut) return clear;
    if (!a || !b || a+b===cut) return outline;
    if (y===gap+1) return light;
    if (y===n-gap-2) return dark;
    return fill;
  };
}

function surface(name, variant, fill, edge, isPanel) {
  const draw = plate(fill,edge,shade,deep,4);
  frame('',6,draw);
  frame('mask',6,plate(ink,ink,ink,ink,4));
  margins('',4);
  if (isPanel) {
    frame('thick',6,draw);
    margins('thick',4,8);
  }
  // Keep Plasma's shadow geometry but leave the floating panel's gutter clear.
  frame('shadow',6,(x,y,n) => {
    const d = Math.min(x,y,n-1-x,n-1-y);
    if (isPanel || d===0 || d>=5) return clear;
    return ink + '/' + [0,0.04,0.08,0.14,0.22][d];
  });
  margins('shadow',6);
  margins('shadow',6,6,'inset');
  save(name,variant);
}

// The popup mask and the heading caps share a stepped silhouette.
// Leave the first pixel to the frame when a heading extends to the edge.
const rim = '#75627a';
const corner = [7, 4, 4, 4, 1, 1, 1];
function popupEdge(u,v) {
  if (u<(corner[v]??0)) return clear;
  if (u===(corner[v]??0) || v===(corner[u]??0)) return rim;
  return null;
}

function popup(variant, alpha) {
  const edge = (x,y,n) => popupEdge(Math.min(x,n-1-x), Math.min(y,n-1-y));
  frame('', 8, (x,y,n)=>edge(x,y,n) ?? '#272331'+alpha);
  frame('mask', 8, (x,y,n)=>edge(x,y,n)===clear ? clear : ink);
  // Match Plasma's default padding so changing themes preserves popup sizes.
  margins('', 4);
  margins('', 1, 1, 'inset');
  frame('shadow', 10, (x,y,n) => {
    const a = Math.min(x,n-1-x), b = Math.min(y,n-1-y);
    const d = Math.min(a,b,a+b-10);
    if (d<=0 || d>=10) return clear;
    return ink + '/' + (d*d/250).toFixed(3);
  });
  margins('shadow', 10);
  margins('shadow', 10, 10, 'inset');
  save('background',variant,'dialogs');
}

// Plasma reserves eight pixels around desktop applets and six for content.
// Its wallpaper blur uses a separate mask, including the transparent gutter.
function desktopWidget(variant, alpha) {
  hint('hint-stretch-borders');
  for (const prefix of ['', 'blurred']) {
    const edge = (x,y,n) => {
      const u = Math.min(x,n-1-x)-8, v = Math.min(y,n-1-y)-8;
      return u<0 || v<0 ? clear : popupEdge(u,v);
    };
    frame(prefix,16,(x,y,n)=>{
      const border = edge(x,y,n);
      if (border) return border;
      if (y===9) return '#51485b';
      if (y===n-10) return deep;
      return '#262334'+alpha;
    });
    frame(join(prefix,'mask'),16,(x,y,n)=>edge(x,y,n)===clear ? clear : ink);
    margins(prefix,14);
    margins(prefix,8,8,'inset');
  }
  save('background',variant);
}

for (const [variant,alpha] of [['','/0.94'],['translucent','/0.86'],['opaque',''],['solid','']]) {
  desktopWidget(variant,alpha);
  surface('panel-background',variant,plum+alpha,trim,true);
  surface('tooltip',variant,'#362f41'+alpha,muted,false);
  popup(variant,alpha);
}

// PlasmaExtras only uses these when dialogs/background is also in the theme.
// Mirror the continuous divider for the footer.
hint('hint-stretch-borders');
for (const part of ['header','footer']) {
  const header = part==='header';
  frame(part, 12, (x,y,n) => {
    const v = header ? y : n-1-y;
    const u = Math.min(x,n-1-x);
    if (popupEdge(u,v)) return clear;
    if (v===n-1) return trim;
    if (v===1) return header ? '#51485b' : deep;
    return header ? '#332e40' : plum;
  });
}
margins('',6);
save('plasmoidheading');

// Kickoff's page selector and the tray's expanded item use the same tabs.
const tab = plate('#35465f',ocean,'#455c78','#303d55',3,1);
for (const edge of ['north','south','west','east']) {
  const vertical = edge==='west' || edge==='east';
  const prefix = edge+'-active-tab';
  frame(prefix, 6, (x,y,n) => {
    const [along,across] = vertical ? [y,x] : [x,y];
    const d = edge==='south' || edge==='east' ? n-1-across : across;
    const inset = Math.min(along,n-1-along);
    if (d===2 && inset>=5) return gold;
    if (d===3 && inset>=5) return inset===5 ? cream : sand;
    return tab(x,y,n);
  });
  margins(prefix,vertical ? 8 : 6,vertical ? 6 : 8);
}
save('tabbar');

const tasks = {
  normal:    [clear,clear,gold],
  minimized: [clear,clear,'#92849e'],
  focus:     ['#35465f',ocean,gold],
  hover:     [raised,trim,blue],
  attention: ['#553748','#9e4539',coral],
  progress:  [mint+'/0.18',clear,mint],
};
for (const [side,distance] of Object.entries({
  '': (x,y,n)=>n-1-y, north: (x,y)=>y, west: x=>x, east: (x,y,n)=>n-1-x,
})) {
  for (const [state,[fill,outline,accent]] of Object.entries(tasks)) {
    const prefix = join(side,state);
    const base = plate(fill,outline,fill,fill,2,1);
    frame(prefix,6,(x,y,n) => {
      const pos = side==='west' || side==='east' ? y : x;
      const d = distance(x,y,n);
      const inset = Math.min(pos,n-1-pos);
      if (inset>=6) {
        if (state==='minimized') return d===2 && (pos-6)%6<3 ? accent : clear;
        if (d===2 || (d===3 && state!=='normal')) return accent;
        if (d===4 && state==='attention') return cream;
      }
      if (inset===5 && d===3 && state==='focus') return cream;
      if (inset===4 && d===2 && state==='normal') return bronze;
      return base(x,y,n);
    },6);
    margins(prefix,4);
  }
}
save('tasks');

element('vertical-line',2,16,x=>x ? trim : deep);
element('horizontal-line',16,2,(x,y)=>y ? trim : deep);
save('line');

for (const [state,draw] of Object.entries({
  normal: plate(raised,'#796b81',trim,shade),
  pressed: plate('#394d67',blue,deep,ocean),
  'mask-normal': plate(ink,ink),
  'toolbutton-hover': plate(raised,muted,trim,shade),
  'toolbutton-pressed': plate(ocean,blue,'#334765',ocean),
})) {
  frame(state,4,draw);
  margins(state,6,4);
}
for (const [state,color] of Object.entries({focus:blue,'toolbutton-focus':blue,hover:gold,shadow:ink+'/0.5'})) {
  frame(state,4,(x,y,n)=>state==='shadow' && y!==n-1 ? clear : plate(clear,color,clear,clear,3)(x,y,n));
  margins(state,1);
}
save('button');

frame('base',4,plate(deep,trim,ink,plum));
margins('base',6,5);
hint('hint-focus-over-base');
for (const state of ['hover','focus','focusframe']) {
  frame(state,4,plate(clear,state==='hover'?gold:blue,clear,clear,3));
  margins(state,1);
}
save('lineedit');

for (const name of ['listitem','viewitem']) {
  const list = name==='listitem';
  const states = list ? ['normal','pressed','section','hover'] :
    ['normal','selected','hover','selected+hover'];
  for (const state of states) {
    const selected = state==='pressed' || state.startsWith('selected');
    const fill = selected ? ocean : state==='section' ? deep :
      state==='hover' ? (list ? sand+'/0.10' : raised) : clear;
    const edge = state.endsWith('hover') ? muted : selected ? denim : fill;
    const draw = plate(fill,edge);
    // Highlight is shared by the launcher grid, categories and hidden tray.
    frame(state,list ? 4 : 6,(x,y,n)=>{
      if (!list && state!=='normal') {
        const a = Math.min(x,n-1-x), b = Math.min(y,n-1-y);
        if (a+b>=2 && a+b<=5 && (a+b<=3 || !a || !b)) return selected ? blue : gold;
      }
      return draw(x,y,n);
    });
    margins(state,6,4);
  }
  if (list) element('separator',16,1,()=>trim);
  save(name);
}

function sprite(id, rows, palette) {
  element(id,rows[0].length,rows.length,(x,y)=>palette[rows[y][x]] ?? clear);
}
sprite('checkbox',[
  '................','................','................','...........ww...',
  '..........wyy...','.........wyyo...','........wyyo....','...ww..wyyo.....',
  '...wyywyyo......','...oyyyyo.......','....oyyo........','.....oo.........',
  '................','................','................','................',
],{w:cream,y:gold,o:bronze});
const dot = (x,y)=>Math.min(x,7-x)+Math.min(y,7-y)<2 ? clear : y<2 ? cream : y>5 ? bronze : gold;
element('radiobutton',8,8,dot);
save('checkmarks');

hint('hint-size',16,16);
for(const [id,fill,edge] of [
  ['normal',raised,'#88798c'],['checked',deep,muted],['focus',clear,blue],
  ['hover',clear,gold],['shadow',clear,clear],
]) {
  const n = id==='focus' ? 20 : id==='hover' ? 18 : 16;
  const cuts = n===16 ? [5,3,2,1,1] : [6,4,3,2,1,1];
  element(id,n,n,(x,y)=>{
    const a=Math.min(x,n-1-x), b=Math.min(y,n-1-y);
    if (a<(cuts[b]??0)) return clear;
    return a===(cuts[b]??0) || b===(cuts[a]??0) ? edge : fill;
  });
}
element('symbol',8,8,dot);
save('radiobutton');

function knob(id,kind,vertical=false) {
  const [base,ridge,low] = {
    plain:[sand,cream,muted], active:[gold,cream,bronze], pressed:[bronze,gold,shade],
    hover:[cream,'#ffffff',gold],
  }[kind];
  const face=plate(base,ink,ridge,low,3);
  element(id,16,16,(x,y)=>{
    const [u,v]=vertical?[y,x]:[x,y];
    if (v>=5 && v<=10 && (u===6 || u===9)) return kind==='pressed'?cream:shade;
    return face(x,y,16);
  });
}
const ring = (id,c) => element(id,20,20,(x,y)=>plate(clear,c,clear,clear,4)(x,y,20));
const shadow = id => element(id,16,18,(x,y)=> y>=16 && x>=3 && x<13 ? ink+'/0.55' : clear);
hint('hint-bar-size',36,14);
frame('inactive',4,plate(deep,trim,ink,deep));
frame('active',4,plate('#0b5e65',mint,'#0b8a8f','#0b5e65'));
knob('handle','plain');
knob('handle-active','active');
knob('handle-hover','hover');
knob('handle-pressed','pressed');
ring('handle-focus',blue);
shadow('handle-shadow');
save('switch');

hint('hint-handle-size',16,16);
frame('groove',3,plate(deep,trim,ink,deep,1));
frame('groove-highlight',3,plate(denim,ocean,blue,denim,1));
for (const axis of ['horizontal','vertical']) {
  const prefix=axis+'-slider-';
  knob(prefix+'handle','active',axis==='vertical');
  shadow(prefix+'shadow');
  ring(prefix+'focus',blue);
  ring(prefix+'hover',cream);
}
save('slider');

hint('hint-scrollbar-size',10,10);
for (const axis of ['vertical','horizontal']) frame('background-'+axis,3,plate(deep,deep));
frame('slider',4,plate('#88798c',plum,'#ac9db0',trim,1,1));
frame('mouseover-slider',4,plate(sand,plum,cream,muted,1,1));
save('scrollbar');

for (const axis of ['horizontal','vertical']) {
  hint('hint-tile-center');
  hint('hint-bar-size',axis==='horizontal'?32:10,axis==='horizontal'?10:32);
  for (const active of [true,false]) {
    frame(active?'bar-active':'bar-inactive',2,(x,y,n)=>{
      const [i,j]=axis==='horizontal'?[x,y]:[y,x];
      if (i===0 || j===0 || i===n-1 || j===n-1) return ink;
      if (i===n-3) return deep;
      if (j===1) return active?'#92f3d3':trim;
      if (j===n-2) return active?'#0b8a8f':deep;
      return active?mint:raised;
    },8);
  }
  save('bar_meter_'+axis);
}

const sparks = [[7,0],[12,2],[14,7],[12,12],[7,14],[2,12],[0,7],[2,2]];
for (const id of ['busywidget','stopped']) {
  element(id,16,16,(x,y)=>{
    const i = sparks.findIndex(([u,v])=>x>=u && x<u+2 && y>=v && y<v+2);
    return i<0 ? clear : [cream,gold,sand,muted,trim,trim,shade,shade][i];
  });
}
save('busywidget');
