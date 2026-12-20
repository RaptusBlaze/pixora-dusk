// Original grid drawings based on the Pixora Dusk portrait and panorama studies.
// Each layer contains opaque, integer-aligned runs grouped by palette color.
import { mkdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const dir = fileURLToPath(new URL('../kde/artwork/', import.meta.url));
mkdirSync(dir, {recursive:true});

function canvas(w,h,scale,sy,lake,random) {
  const svg = [`<svg xmlns="http://www.w3.org/2000/svg" width="${w*scale}" height="${h*scale}" viewBox="0 0 ${w} ${h}" shape-rendering="crispEdges">`];
  const pixels = Array.from({length:h},()=>Array(w));
  function box(x,y,width,height,color) {
    for (let j=Math.max(0,y);j<Math.min(h,y+height);j++)
      pixels[j].fill(color,Math.max(0,x),Math.max(0,x+width));
  }
  function layer(id) {
    const paths = new Map();
    for (const [y,row] of pixels.entries()) {
      for (let x=0;x<w;) {
        const c=row[x];
        let end=x+1;
        while (end<w && row[end]===c) end++;
        if (c) paths.set(c,(paths.get(c)??'')+`M${x} ${y}h${end-x}v1H${x}Z`);
        x=end;
      }
      row.fill(undefined);
    }
    svg.push(`<g id="${id}">`);
    for (const [c,path] of paths) svg.push(`<path fill="#${c}" d="${path}"/>`);
    svg.push('</g>');
  }
  function bands(stops) {
    for (let i=1;i<stops.length;i++) {
      const [start,a]=stops[i-1], [end,b]=stops[i];
      for(let y=start;y<end;y+=2) {
        const mix=(y-start)/(end-start);
        const c=[0,2,4].map(j=>Math.round(parseInt(a.slice(j,j+2),16)*(1-mix)+
          parseInt(b.slice(j,j+2),16)*mix).toString(16).padStart(2,'0')).join('');
        box(0,y,w,2,c);
      }
    }
  }
  function fir(x,base,height,color) {
    const tip=base-height;
    box(x,tip,1,height,color);
    for(let y=3;y<height*0.94;y++) {
      const radius=Math.floor(y*0.175*(0.64+0.36*((y%8)/7)));
      box(x-radius,tip+y,2*radius+1,1,color);
    }
  }
  function ridge(points,color,trees=0) {
    for(let i=1;i<points.length;i++) {
      const [a,b]=points[i-1],[c,d]=points[i];
      for(let x=a;x<c;x++) {
        const y=sy+Math.round(b+(d-b)*(x-a)/(c-a))+random(3)-1;
        box(x,y,1,lake-y,color);
        if(trees && !random(3)) fir(x,y+2,3+random(trees),color);
      }
    }
  }
  return {svg,box,layer,bands,fir,ridge};
}

function landscape(portrait) {
  const [w,h,scale,sx,sy,r,lake] = portrait ? [216,384,5,112,222,27,264] : [455,240,8,203,121,25,155];
  let seed = portrait ? 351 : 127;
  function random(n) {
    seed = (Math.imul(seed,1664525)+1013904223) >>> 0;
    return Math.floor(seed*n/4294967296);
  }
  const {svg,box,layer,bands,fir,ridge}=canvas(w,h,scale,sy,lake,random);
  const night='141426', pine='1b1a30', dusk='28253f', gold='ffbd65', ivory='fff3b2';
  bands([[0,night],[sy-84,'302649'],[sy-52,'554375'],[sy-23,'93567f'],[sy,'e27980'],[sy+14,'ffa27d'],[lake,'ffad80']]);
  layer('twilight');
  for (let i=0;i<195;i++) {
    const x=random(w), y=random(sy-12);
    if(Math.abs(x-sx)>r+3 || y<sy-r-4)
      box(x,y,1,1,['746597','a490c6','ffedb8','736494','b28df9'][random(5)]);
  }
  for(const [x,y] of (portrait ? [[34,31],[186,68],[75,117],[154,161]] :
      [[76,51],[174,24],[224,63],[303,37],[382,30],[349,83]])) {
    box(x-2,y,5,1,'b18af4');
    box(x,y-2,1,5,'b18af4');
    box(x,y,1,1,'fff5ea');
  }
  for(let i=0;i<11;i++)
    box(sx+(portrait?-12:59)+3*i,(portrait?88:44)-i,4,1,i<2?ivory:i<6?'dcb4df':'967bb5');
  layer('stars');
  for(let dy=-r;dy<=r;dy++) {
    const dx=Math.floor(Math.sqrt((r+0.25)**2-dy*dy));
    box(sx-dx,sy+dy,dx*2+1,1,dy<5?ivory:dy<15?'ffdc8b':'ffba79');
  }
  for(let i=0;i<14;i++) {
    const x=random(w), y=sy-40+random(44);
    if(Math.abs(x-sx)<r+16) continue;
    const c=y<sy-21?'a36287':'e67e8b';
    box(x-14,y,26+random(15),1,c);
    box(x-5,y-1,12,1,c);
  }
  box(sx-9,sy+7,21,1,'ffae79');
  box(sx+5,sy+6,20,1,'ffae79');
  layer('sunset');

  ridge(portrait ? [[0,-19],[47,-6],[85,19],[111,23],[153,9],[177,-9],[216,5]] :
    [[0,-17],[41,5],[74,-4],[112,10],[150,-3],[184,12],[195,20],[226,9],[248,3],[277,12],[310,-4],[333,4],[354,-6],[369,0],[405,-21],[455,3]],'87537e');
  ridge(portrait ? [[0,3],[50,8],[90,26],[121,33],[151,24],[191,8],[216,-9]] :
    [[0,-4],[45,5],[96,8],[122,19],[150,11],[194,29],[235,16],[261,20],[281,12],[322,18],[362,6],[401,-8],[455,-4]],'554674',3);
  ridge(portrait ? [[0,6],[39,15],[70,33],[101,41],[124,42],[165,30],[216,8]] :
    [[0,0],[66,8],[107,21],[159,27],[189,34],[203,34],[252,27],[276,16],[308,23],[337,17],[370,2],[455,-5]],'39365a',8);
  layer('ridges');
  bands([[lake,'f39a91'],[lake+18,'ad6b86'],[lake+40,'674f7e'],[lake+68,'39365c'],[h,dusk]]);
  for(let i=0;i<w;i++) {
    const y=random(h-lake);
    box(random(w),lake+y,2+random(16),1,y<18?'9a5777':y<38?'794e76':'484065');
  }
  for(let i=0;i<88;i++) {
    const y=random(62), spread=6+Math.floor(y/3);
    box(sx+random(2*spread)-spread-4,lake+y,3+random(12),1,
      y<10?ivory:y<26?'ffb377':y<41?'f38a7e':'bd6c89');
  }
  layer('lake');
  if(!portrait) {
    for(let x=298;x<w;x++) {
      const rise=Math.min(13,Math.floor((x-298)/5));
      box(x,178-rise+random(2),1,rise+2,pine);
      box(x,180,1,1+random(2)+Math.floor(rise/3),dusk);
    }
    for(const [x,height] of [[340,29],[352,47],[359,37],[369,72],[379,43],[421,66],[435,55],[443,94],[454,68]]) {
      fir(x,171,height,pine);
      for(let y=0;y<height/3;y+=2) {
        const a=Math.floor((height-y*3)/7);
        box(x-a+random(5)-2,182+y,2*a+2,1,dusk);
      }
    }
    for(let i=0;i<33;i++) {
      const y=random(21);
      box(369+random(38),181+y,2+random(7),1,y<9?'e3946b':'a86379');
    }
    layer('headland');
    // Log cabin, porch and chimney.
    box(361,167,52,2,night);
    box(365,151,46,16,night);
    box(380,146,29,21,'513449');
    for(let y=148;y<167;y+=3) box(380,y,29,1,'36283e');
    box(364,152,1,15,'85546a');
    box(362,163,17,1,'825366');
    for(let x=365;x<378;x+=3) box(x,164,1,3,'694256');
    box(398,132,4,9,dusk);
    box(397,132,6,1,'bd7680');
    for(let i=0;i<12;i++) box(399+Math.floor(i/2)+Math.round(Math.sin(i*0.6)),131-i,2+Math.floor(i/5),1,i<6?'aa7290':'916089');
    for(let y=0;y<15;y++) {
      const left=390-Math.floor(y*1.5);
      box(left,136+y,11+Math.floor(y*2.5),1,'61435d');
      box(left,136+y,2+Math.floor(y*2.5),1,pine);
      box(left,136+y,3,1,'bc7683');
      box(391+y,136+y,2,1,'966079');
    }
    box(360,151,56,2,night);
    box(360,150,19,1,'b36d79');
    for(const [x,y,size] of [[371,155,4],[386,155,7],[396,155,7],[388,143,5]]) {
      box(x-1,y-1,size+2,size+2,night);
      box(x,y,size,size,gold);
      box(x,y,size,Math.floor(size/2),ivory);
      box(x+Math.floor(size/2),y,1,size,dusk);
      box(x,y+Math.floor(size/2),size,1,dusk);
    }
    layer('cabin');
  }
  const trees=portrait ? [[0,315,93],[20,313,127],[33,320,78],[46,311,68],[61,329,60],[206,315,129],[180,318,106],[164,325,61],[153,328,44]] :
    [[0,181,88],[13,185,97],[33,195,122],[51,190,83],[69,190,89],[86,184,49],[100,182,34],[109,181,29],[440,174,83],[452,174,78]];
  // Tie the near trees into the sloping banks.
  for(let x=0;x<w;x++) {
    const edge=portrait ? Math.min(x,w-1-x) : x;
    if (portrait && edge<80) box(x,266+Math.floor(edge*0.85),1,h,pine);
    if (!portrait && edge<125) {
      const y=158+Math.floor(edge*0.18);
      box(x,y,1,186-y,pine);
      box(x,186,1,Math.floor((125-edge)*0.15),dusk);
    }
  }
  for (const [x,y,height] of trees) fir(x,y,height,pine);
  for(let x=0;x<w;x++) {
    const distance=Math.abs(2*x/w-1);
    const y=Math.round(h-(portrait?40:14)-(portrait?53:44)*distance**2)+random(3);
    box(x,y,1,h,night);
    if(!random(4)) fir(x,y+2,3+random(6),night);
  }
  for(let i=0;i<52;i++) {
    const x=random(w);
    if(Math.abs(x-w/2)<w/4) continue;
    box(x,h-2-random(portrait?66:35),1,1,random(2)?gold:'ba7581');
  }
  layer('shore');
  svg.push('</svg>');
  writeFileSync(dir+(portrait?'portrait':'panorama')+'.svg',svg.join('\n')+'\n');
}
landscape(false);
landscape(true);

// Dawn at the lookout. Keep the central valley clear for Plasma Login.
function dawn(portrait) {
  const [w,h,scale,sx,sy,r,lake,tx] = portrait ? [216,384,5,165,128,21,240,37] : [480,270,8,363,117,27,166,93];
  let seed=296;
  function random(n) {
    seed=(Math.imul(seed,1664525)+1013904223)>>>0;
    return Math.floor(seed*n/4294967296);
  }
  const {svg,box,layer,bands,fir,ridge}=canvas(w,h,scale,sy,lake,random);
  const night='131427',pine='201e39',blue='332d51',gold='ffbc6c',cream='fff1b0';
  bands([[0,'12132c'],[sy-82,'2a2b56'],[sy-50,'58467a'],[sy-26,'9c5980'],[sy-7,'ea7978'],[sy+15,'ffaf7a'],[lake,'f99889']]);
  for(let i=0;i<w/2;i++) {
    const x=random(w),y=random(sy-28);
    if(Math.abs(x-w/2)>w/7 || random(4)===0)
      box(x,y,1,1,['726ca9','ada7ce','ffdeb4','6f6496'][random(4)]);
  }
  for(const [x,y] of [[24,33],[tx+27,49],[sx-36,27],[w-30,60]]) {
    box(x,y-2,1,5,'9c8ada'); box(x-1,y,3,1,'dac8ee'); box(x,y,1,1,cream);
  }
  for(let y=-r;y<=r;y++) {
    const dx=Math.floor(Math.sqrt((r+0.3)**2-y*y));
    box(sx-dx,sy+y,dx*2+1,1,y<2?'fff8cb':y<9?'ffe4a1':gold);
  }
  for(let i=0;i<27;i++) {
    const x=random(w), y=sy+random(53)-47;
    if(Math.abs(x-sx)<r+25 && y<sy+4) continue;
    const c=y<sy-26?'97557f':y<sy-11?'cb6781':'fc9281';
    const span=8+random(32);
    box(x,y,span,2,c); box(x+3,y-2,span/2|0,2,c);
    box(x-6,y+2,span+13,1,y<sy-26?'b46086':'ff9b82');
  }
  box(sx-r-6,sy+5,r+13,1,'ffb17a'); box(sx+6,sy+9,r+6,2,'ffb17a');
  for(const [x,y] of [[sx-48,sy-15],[sx-38,sy-21],[sx-32,sy-12]]) {
    box(x-3,y,2,1,blue); box(x+2,y,2,1,blue); box(x-1,y+1,3,1,blue);
  }
  layer('first-light');
  ridge(portrait ? [[0,-12],[67,28],[90,11],[128,36],[160,21],[184,33],[216,1]] :
    [[0,-10],[83,15],[134,-7],[176,4],[205,-9],[230,3],[257,-7],[274,0],[313,-17],[354,13],[380,19],[415,-3],[433,3],[480,-20]],'a85d7c');
  ridge(portrait ? [[0,24],[45,43],[99,28],[130,51],[216,35]] :
    [[0,5],[118,11],[142,2],[229,16],[266,3],[315,25],[344,15],[380,31],[480,1]],'704774',3);
  ridge(portrait ? [[0,11],[49,34],[107,51],[151,78],[216,16]] :
    [[0,-7],[182,34],[217,24],[256,31],[276,27],[348,45],[386,41],[480,-2]],'473860',6);
  layer('mountains');
  bands([[lake,'bd697e'],[lake+22,'774871'],[lake+45,'484067'],[h,'22203d']]);
  for(let i=0;i<w;i++) {
    const y=random(h-lake);
    box(random(w),lake+y,random(14)+2,1,y<26?'985575':'453660');
  }
  for(let i=0;i<145;i++) {
    const y=random(75), spread=4+Math.floor(y*0.34);
    box(sx+random(2*spread)-spread-5,lake+y,random(12)+2,1,y<10?cream:y<21?gold:y<43?'f6847a':'a35a80');
  }
  layer('water');
  // Reflected forest and sloping banks frame a sheltered inlet.
  for(let x=0;x<w;x++) {
    const left=x<sx;
    const slope=left ? (sx-x)/sx : (x-sx)/(w-sx);
    if(slope<0.12) continue;
    const bank=lake+3+Math.floor(slope*23);
    const rise=Math.floor(slope*(left?77:65));
    box(x,bank-rise+random(2)-1,1,rise+2,blue);
    if(!random(3)) fir(x,bank-rise+2,3+random(2+Math.floor(slope*24)),blue);
    box(x,bank,1,random(4)+Math.floor(rise/5),blue);
  }
  layer('treeline');
  const base=lake-(portrait?31:14);
  const deck=base-44;
  for(let i=0;i<47;i++) {
    const dx=11+Math.floor(i/10);
    for(const sign of [-1,1]) {
      box(tx+sign*dx,deck+i,3,1,pine);
      box(tx+sign*(Math.floor((i%22)*1.25)-12),deck+i,2,1,pine);
    }
  }
  for(const y of [deck,deck+22,deck+42]) box(tx-15,y,33,2,pine);
  box(tx-17,deck-17,34,16,pine);
  for(let i=0;i<6;i++) {
    box(tx-14+i*5,deck-14,4,8,i===2?'be6554':gold);
    box(tx-14+i*5,deck-14,4,4,i===2?gold:cream);
  }
  for(let y=0;y<9;y++) {
    box(tx-2*y-4,deck-26+y,9+4*y,1,pine);
    box(tx+2*y+2,deck-26+y,3,1,'df796c');
  }
  box(tx-22,deck-18,45,2,night);
  box(tx-22,deck,45,3,night); box(tx-22,deck-5,45,1,pine);
  for(let x=-22;x<=22;x+=4) box(tx+x,deck-5,1,5,pine);
  box(tx-6,deck-43,1,20,night); box(tx-9,deck-37,7,1,pine);
  box(tx-6,deck-44,1,2,'ff7069');
  layer('lookout');
  for(let x=0;x<w;x++) {
    const y=base-5+Math.floor(Math.max(0,x-tx)*(portrait?0.79:0.46))+random(3);
    const shore=lake+(portrait?26:43)+random(2);
    if(y<shore) box(x,y,1,shore-y,pine);
    const d=Math.abs(2*x/w-1);
    box(x,h-24-Math.round(d*d*60)+random(4),1,h,night);
  }
  for(const [x,y,size] of [[0,base,104],[tx-34,base,71],[tx-23,base,38],[tx+29,base+13,46],
      [tx+46,base+27,51],[w-8,h-56,126],[w-28,h-44,84],[w-41,h-41,64]]) fir(x,y,size,pine);
  for(let i=0;i<66;i++) {
    const x=random(w), d=Math.abs(2*x/w-1);
    if(d>0.32) fir(x,h-18-Math.floor(d*d*60),6+random(40),night);
  }
  for(let i=0;i<46;i++) {
    const x=random(w);
    if(Math.abs(2*x/w-1)>0.48) box(x,h-10-random(42),1,1,random(2)?gold:'b57289');
  }
  layer('shore');
  svg.push('</svg>');
  writeFileSync(dir+(portrait?'dawn-portrait':'dawn')+'.svg',svg.join('\n')+'\n');
}
dawn(false);
dawn(true);
