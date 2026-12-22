// Run with Node.js. One 16×16 pixel grid drives both KWin SVG and Xcursor.
import { mkdirSync, writeFileSync, symlinkSync, readlinkSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../kde/icons/PixoraDusk/', import.meta.url));
const colors = {
  x: '3e3546', s: '625565', w: 'ffffff', i: 'fff1cd', k: 'e3c896',
  y: 'fbff86', a: 'fbb954', o: 'cd683d', r: 'f68181', g: '91db69',
};
const sizes = [16, 24, 32, 48, 64, 96];
const shapes = new Map();

function grid(...rows) {
  return Array.from({length: 256}, (_, i) => rows[i >> 4]?.[i % 16] ?? '.');
}
function stamp(base, x, y, ...rows) {
  const frame = base.slice();
  rows.forEach((row, j) => [...row].forEach((c, i) => {
    if (c !== '.') frame[(j+y)*16+i+x] = c;
  }));
  return frame;
}
function turn(frame, transform) {
  return frame.map((_, i) => {
    const [x,y] = transform(i % 16, i >> 4);
    return frame[16*y+x];
  });
}
const flip = f => turn(f, (x,y) => [15-x,y]);
const rotate = f => turn(f, (x,y) => [y,15-x]);
function add(name, frame, x=7, y=7) {
  const frames = Array.isArray(frame[0]) ? frame : [frame];
  for (const f of frames) {
    if (f.length !== 256 || f.some(c => c !== '.' && !colors[c]))
      throw new Error('Invalid pixels in '+name);
  }
  shapes.set(name, {frames, x, y});
}

const arrow = grid(
  '.xx',
  '.xwx',
  '.xwwx',
  '.xwiix',
  '.xwiiix',
  '.xwiiiix',
  '.xwiiiiix',
  '.xwiiiiiix',
  '.xwiiiiiiix',
  '.xwiiikyyyyx',
  '.xwiiaaaxxxx',
  '.xwaxxyax',
  '.xax.xyaax',
  '.xx...xaax',
  '......xoox',
  '.......xx');
add('default', arrow, 1, 0);
add('right_ptr', flip(arrow), 14, 0);
const hand = grid(
  '.....xx',
  '....xwix',
  '....xwix',
  '....xwix',
  '....xwixxx',
  '....xwixwixxx',
  '....xwixwixwixx',
  '.xx.xwiiiixwixix',
  'xwixxwiiiiiiiikx',
  'xwiixiiiiiiiiikx',
  '.xwiiiiiiiiiikx',
  '..xwiiiiiiiiikx',
  '...xkkkkkkkkkx',
  '....xxxxxxxxx',
  '....xyaaaaaox',
  '....xxxxxxxxx');
add('pointer',hand,5,0);
const cuff = ['....xxxxxxxx','....xyaaaaox','....xxxxxxxx'];
add('openhand',grid(
  '',
  '......xx',
  '...xxxwwxxx',
  '..xwwxwixwwx',
  '..xwixwixwixxx',
  '..xwixwixwixwix',
  '..xwiikiiikxwix',
  '.xxwiiiiiiiiikx',
  'xwixiiiiiiiiikx',
  'xwiwiiiiiiiikx',
  '.xwiiiiiiiiikx',
  '..xwiiiiiiikx',
  '...xkkkkkkkx',
  ...cuff));
add('dnd-move',grid(
  '', '', '',
  '.....xx.xx',
  '..xxxwwxwwxxx',
  '.xwwxwixwixwwx',
  '.xwixwixwixwix',
  '..xwikiiikiikx',
  '.xxwiiiiiiiikx',
  'xwixiiiiiiiikx',
  'xwiiiiiiiiiikx',
  '.xkwiiiiiiikx',
  '..xxkkkkkkkx',
  ...cuff));

const caret = grid('...xxxx..xxxx','...xwyaxxyawx','...xxxiwwixxx',
  ...Array(10).fill('......xwix'),'...xxxiwwixxx','...xwyaxxyawx','...xxxx..xxxx');
add('text',caret);
add('vertical-text',rotate(caret));
const cross = grid('.......xx',...Array(4).fill('......xwix'),'.......xx',
  'xxxxx......xxxxx','xwiiix.xx.xiiiwx','xkaakx.xx.xkaakx','xxxxx......xxxxx',
  '.......xx',...Array(4).fill('......xwix'),'.......xx');
add('crosshair',cross);
add('cell',stamp(cross,4,4,'..xxxx','..xwix','xxxwixxx','wwwyyiii','kkkaaakk','xxxkaxxx','..xkax','..xxxx'));
const up = grid('.......xx','......xwwx','.....xwiikx','....xwiiiikx','...xwiiiiiikx','..xwiiiiiikkx',
  '..xxxxxaaxxxx','......xyax',...Array(6).fill('......xyax'),'......xoox','.......xx');
add('center_ptr',up,7,0);
for (const [i,name] of ['up-arrow','right-arrow','down-arrow','left-arrow'].entries()) {
  const [x,y] = [[7,0],[15,7],[8,15],[0,8]][i];
  add(name,[up,rotate(up),rotate(rotate(up)),flip(rotate(up))][i],x,y);
}
const vert = grid('.......xx','......xwwx','.....xwiikx','....xwiiiikx','...xwiiiiiikx','...xxxxiixxxx',
  '......xyax','......xyax','......xyax','......xyax','...xxxxiixxxx','...xwiiiiiikx','....xwiiiikx','.....xwiikx','......xkkx','.......xx');
const diag = grid('','.xxxxxxx','.xwwwwix','.xwiiix','.xwiiax','.xwiiaax','.xixxaaax',
  '.xx..xyaax','......xyaax..xx','.......xyaaxxix','........xyaaiix','.........xaiiix',
  '.........xiiiix','........xiiiikx','.......xxxxxxx');
add('size_ver',vert);
add('size_hor',rotate(vert));
add('size_fdiag',diag);
add('size_bdiag',flip(diag));
const row = stamp(vert,0,6,'xxxxxxxxxxxxxxxx','xwiiiiiiiiiiiikx','xyaaaaaaaaaaaaox','xxxxxxxxxxxxxxxx');
add('row-resize',row);
add('col-resize',rotate(row));
const move = grid('.......xx','......xwwx','.....xwiikx','....xwiiiikx','...x.xxaaxx.x',
  '..xwx.xyax.xwx','.xwixxxyaxxxiwx','xwiiiiaayaiiiiwx','xwiiiiaayaiiiiwx',
  '.xkixxxyaxxxikx','..xkx.xyax.xkx','...x.xxaaxx.x','....xwiiiikx','.....xwiikx','......xkkx','.......xx');
add('fleur',move);
add('all-scroll',stamp(move,5,5,'.xxxx.','xwiiix','xiyyax','xiyaax','xkaaox','.xxxx.'));

const sign = grid('.....xxxxxx','...xxwwwwwwxx','..xwrrrrrrrrrx','.xwrrxxxxxxrrrx',
  '.xwrrrx....xrrx','xwrxrrrx....xrrx','xwrxxrrrx...xrrx','xwrx.xrrrx..xrrx',
  'xrrx..xrrrx.xrox','xrrx...xrrrxxrox','xrrx....xrrrxrox','.xrrx....xrrrox',
  '.xrrrxxxxxxrrox','..xrrrrrrrroox','...xxooooooxx','.....xxxxxx');
add('not-allowed',sign);
const small = grid('xx','xwx','xwix','xwiix','xwiiix','xwiiiix','xwiiiiix','xwiiiaaax',
  'xwixaaxxx','xix.xaax','xx...xox','......x');
const badge = (...rows) => stamp(small,7,7,...rows);
add('no-drop',badge('..xxxxx','.xrrrrrx','xrrxxxrrx','xrrrxxxrx','xrxrrrxrx','xrxxxrrrx','xrrxxxrrx','.xrooorx','..xxxxx'),0,0);
add('copy',badge('.xxxxxxx','xwwwwwwwx','xwiioiiix','xwiioiiix','xioooooix','xwiioiiix','xkiioiiix','xkkkkkkkx','.xxxxxxx'),0,0);
add('alias',badge('...xxxxxx','...xyyaax','....xaiax','..xxaaxax','.xwaax.xx','xwaax','xwix','xkkx','.xx'),0,0);
add('context-menu',badge('xxxxxxxxx','xwwwwwwwx','xixxxxxix','xiiiiiiix','xixxxxxix','xiiiiiiix','xixxxxxix','xkkkkkkkx','xxxxxxxxx'),0,0);
add('help',stamp(small,8,3,
  '..xxxx',
  '.xwyyyx',
  'xwyyyyax',
  'xyaxxyax',
  '.xx.xyax',
  '...xyax',
  '..xyax',
  '..xaax',
  '...xx',
  '..xxxx',
  '..xwyx',
  '..xaax',
  '...xx'),0,0);
const lens = grid('...xxxxxx','..xwwwwwix','.xwiiiiiiix','xwiiiiiiiikx','xwiiiiiiiikx','xwiiiiiiiikx',
 'xwiiiiiiiikx','xwiiiiiiiikx','xiiiiiiiiikx','.xiiiiiiikxx','..xkkkkkkxyax','...xxxxxx.xyax',
 '...........xyax','............xyax','.............xox','..............x');
add('zoom-in',stamp(lens,3,3,'..oo','..oo','oooooo','oooooo','..oo','..oo'),5,5);
add('zoom-out',stamp(lens,3,5,'oooooo','oooooo'),5,5);
const pencil = grid('............xx','...........xwrx','..........xwrrox','.........xwwrox','........xyawxx',
 '.......xyaax','......xyaax','.....xyaax','....xyaax','...xyaax','..xyaax','.xwwkx','.xikx','xkkx','xxx','x');
add('pencil',pencil,0,15);
add('color-picker',stamp(pencil,5,0,'......xxx','.....xwkkx','....xwiikx','...xxwikx','..xwkkxx',
  '..xxwkkx','.xwixxkx','xwix..x'),0,15);
add('x-cursor',grid('','.xxx........xxx','.xwix......xwix','.xwiix....xwiix','..xwiix..xwiix','...xwiixxwiix',
 '....xwiiiikx','.....xiyaax','.....xiyaax','....xwiiiikx','...xwiixxwiix','..xwiix..xwiix',
 '.xwiix....xwiix','.xkix......xkix','.xxx........xxx'));
add('pirate',grid('....xxxxxxxx','..xxwwwwwwwwxx','.xwwiiiiiiiiikx','.xwiiiiiiiiiikx','xwiiiiiiiiiiiikx',
 'xwixxxxiiixxxxkx','xwixxxxiiixxxxkx','xwixxxxiiixxxxkx','.xiiiiixxiiiikx','.xkkiixxxxiikkx',
 '..xxxiiiiiixxx','....xixixixx','....xixixixx','....xkxkxkxx','.....xxxxxx'));
function spinner(base, points, phase, size) {
  let frame = base;
  points.forEach(([x,y],i)=>{
    const c = 'wyyakkss'[(phase-i+8)%8];
    frame = stamp(frame,x,y,...Array(size).fill(c.repeat(size)));
  });
  return frame;
}
const ring = [[6,1],[10,2],[12,6],[10,10],[6,12],[2,10],[1,6],[2,2]];
const mini = [[10,7],[12,8],[13,10],[12,12],[10,13],[8,12],[7,10],[8,8]];
for (const [name,points,size,base,hot] of [['wait',ring,3,grid(),7],['progress',mini,2,small,0]]) {
  const frames = Array.from({length:8},(_,i)=>{
    const frame = spinner(base,points,i,size);
    const out=frame.slice();
    frame.forEach((c,k)=>{
      if(c==='.') return;
      for(const p of [k-1,k+1,k-16,k+16])
        if (p>=0 && p<256 && Math.abs(p%16-k%16)<=1 && frame[p]==='.') out[p]='x';
    });
    return out;
  });
  add(name,frames,hot,hot);
}

// Store complete frames at each size. Xcursor images use little-endian ARGB.
function binary({frames,x,y}) {
  const type=0xfffd0002, chunks=[], toc=[];
  let offset=16+12*sizes.length*frames.length;
  function words(...values) {
    const b=Buffer.alloc(values.length*4);
    values.forEach((v,i)=>b.writeUInt32LE(v,i*4));
    return b;
  }
  for (const size of sizes) for (const frame of frames) {
    const hot=n=>Math.min(size-1,Math.round(n*size/16));
    const head=words(36,type,size,1,size,size,hot(x),hot(y),frames.length>1?90:0);
    const pixels=Buffer.alloc(size*size*4);
    for(let j=0;j<size;j++) for(let i=0;i<size;i++) {
      const src=n=>Math.floor((n+0.5)*16/size);
      const c=frame[src(i)+16*src(j)];
      if(c!=='.') pixels.writeUInt32LE(parseInt('ff'+colors[c],16),4*(i+j*size));
    }
    toc.push(words(type,size,offset));
    chunks.push(head,pixels);
    offset+=head.length+pixels.length;
  }
  return Buffer.concat([words(0x72756358,16,0x10000,toc.length),...toc,...chunks]);
}
function svg(frame) {
  const paths={};
  frame.forEach((c,i)=>{
    if(c!=='.') paths[c]=(paths[c]??'')+'M'+i%16+' '+(i>>4)+'h1v1h-1z';
  });
  return ['<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16" shape-rendering="crispEdges">',
    ...Object.entries(paths).map(([c,d])=>'  <path fill="#'+colors[c]+'" d="'+d+'"/>'),'</svg>',''].join('\n');
}

// Common Wayland, Qt, CSS and legacy X11 names, grouped by artwork.
const aliases = {
  default: 'arrow left_ptr top_left_arrow op_left_arrow wayland-cursor',
  center_ptr: 'centre_ptr',
  'up-arrow': 'up_arrow sb_up_arrow base_arrow_up based_arrow_up',
  'down-arrow': 'down_arrow sb_down_arrow base_arrow_down based_arrow_down',
  'left-arrow': 'left_arrow sb_left_arrow',
  'right-arrow': 'right_arrow sb_right_arrow',
  text: 'xterm ibeam',
  pointer: 'hand hand1 hand2 pointing_hand pointing-hand 9d800788f1b08800ae810202380a0822 e29285e634086352946a0e7090d73106',
  openhand: 'grab open-hand 9141b49c8149039304290b508d208c40',
  'dnd-move': 'closedhand closed-hand grabbing dnd-none 05e88622050804100c20044008402080 4498f0e0c1937ffe01fd06f973665830 9081237383d90e509aa00f00170e968f fcf21c00b30f7e3f83fe0dfd12e71cff',
  fleur: 'move size_all size-all all-resize',
  'all-scroll': 'all_scroll',
  size_ver: 'size-ver n-resize s-resize ns-resize sb_v_double_arrow v_double_arrow top_side bottom_side 00008160000006810000408080010102 14fef782d02440884392942c11205230',
  size_hor: 'size-hor e-resize w-resize ew-resize sb_h_double_arrow h_double_arrow left_side right_side 028006030e0e7ebffc7f7070c0600140 2870a09082c103050810ffdffffe0204',
  size_bdiag: 'size-bdiag ne-resize sw-resize nesw-resize top_right_corner bottom_left_corner fd_double_arrow ur_angle ll_angle fcf1c3c7cd4491d801f1e1c78f100000',
  size_fdiag: 'size-fdiag nw-resize se-resize nwse-resize top_left_corner bottom_right_corner bd_double_arrow ul_angle lr_angle c7088f0f3e6c8088236ef8e1e3e70000',
  'col-resize': 'split_h',
  'row-resize': 'split_v',
  crosshair: 'cross tcross diamond-cross diamond_cross cross-reverse cross_reverse',
  cell: 'plus',
  wait: 'watch busy clock',
  progress: 'half-busy left_ptr_watch 00000000000000020006000e7e9ffc3f 08e8e1c95fe2fc01f976f1e063a24ccd 3ecb610c1bf2410f44200f48c40d3599',
  copy: 'dnd-copy 1081e37283d90000800003c07f3ef6bf 6407b0e94181790501fd1e167b474872 b66166c04f8c3109214a4fbd64a50fc8',
  alias: 'link dnd-link 3085a0e285430894940527032f8b26df 640fb0e74195791501fd1ed57b41487f a2a266d0498c3104214a47bd64ab0fc8',
  help: 'left_ptr_help question_arrow whats_this dnd-ask 5c6cd98b3f3ebcb1f9c7f1c204630408 d9ce0ab605698f320427677b458ad60b',
  'not-allowed': 'circle crossed_circle forbidden 03b6e0fcb3499374a867c041f52298f0',
  'no-drop': 'dnd-no-drop',
  pencil: 'draft',
  'x-cursor': 'X_cursor',
};
for(const [name,shape] of shapes) {
  const dir=root+'cursors_scalable/'+name;
  mkdirSync(dir,{recursive:true});
  writeFileSync(root+'cursors/'+name,binary(shape));
  const metadata=shape.frames.map((frame,i)=>{
    const animated=shape.frames.length>1;
    const filename=name+(animated?'-'+i:'')+'.svg';
    writeFileSync(dir+'/'+filename,svg(frame));
    return {filename,hotspot_x:shape.x,hotspot_y:shape.y,nominal_size:16,...(animated?{delay:90}:{})};
  });
  writeFileSync(dir+'/metadata.json',JSON.stringify(metadata,null,2)+'\n');
}
for (const [name,list] of Object.entries(aliases)) {
  if (!shapes.has(name)) throw new Error(name);
  for (const alias of list.split(' ')) for(const dir of ['cursors','cursors_scalable']) {
    const dest=root+dir+'/'+alias;
    if (!existsSync(dest)) symlinkSync(name,dest);
    else if (readlinkSync(dest)!==name) throw new Error('Conflicting alias '+alias);
  }
}
console.log(shapes.size+' cursor designs');
