import { mkdirSync, writeFileSync } from 'node:fs';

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

function writeSheet(dir, name) {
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

const join = (prefix, part) => [prefix, part].filter(Boolean).join('-');
// Cut the drawing into the nine parts used by KSvg.FrameSvg. A tile can
// repeat in the center, while the corners keep their original pixel size.
function frame(prefix, border, paint, tile=2, center='center') {
  const total = 2*border + tile;
  const starts = [0,border,border+tile], lengths = [border,tile,border];
  for (const [j,v] of ['top','','bottom'].entries()) {
    for (const [i,h] of ['left','','right'].entries()) {
      element(join(prefix, v+h || center), lengths[i], lengths[j],
        (x,y) => paint(starts[i]+x, starts[j]+y, total));
    }
  }
}

// A profile lists the transparent pixels at the start of each corner row.
// Include the previous row's first pixel in the rim so adjoining runs share
// an edge, even where a step spans several pixels. Null means interior.
function steppedEdge(u, v, profile, outline) {
  if (u < 0 || v < 0 || u < (profile[v] ?? 0)) return clear;
  return v === 0 || u <= (profile[v-1] ?? 0) ? outline : null;
}

// Small controls use a diagonal cut. Window frames use a stepped profile.
function plate(fill, outline, light=fill, dark=fill, cut=2, gap=0) {
  return (x,y,n) => {
    const a = Math.min(x,n-1-x)-gap, b = Math.min(y,n-1-y)-gap;
    if (Array.isArray(cut)) {
      const edge = steppedEdge(a,b,cut,outline);
      if (edge !== null) return edge;
    } else {
      if (a<0 || b<0 || a+b<cut) return clear;
      if (!a || !b || a+b===cut) return outline;
    }
    if (y===gap+1) return light;
    if (y===n-gap-2) return dark;
    return fill;
  };
}

function sprite(id, rows, palette) {
  element(id,rows[0].length,rows.length,(x,y)=>palette[rows[y][x]] ?? clear);
}

export { element, frame, join, plate, sprite, steppedEdge, writeSheet };
