// Kvantum names the center after the state itself, without a -center suffix.
import { fileURLToPath } from 'node:url';
import { element, frame, plate, sprite, writeSheet } from './pixel-sheet.mjs';

const ink = '#191621', base = '#211e29', plum = '#2d2936', raised = '#403949';
const edge = '#625565', light = '#88798c', cream = '#fff1cd', gold = '#fbb954';
const blue = '#8fd3ff', ocean = '#365982', mint = '#30e1b9', clear = 'none';
const box = (name, paint, border = 4) => frame(name, border, paint, 2, '');
const solid = color => () => color;

const cross = ['##....##','###..###','.######.','..####..','..####..','.######.','###..###','##....##'];

for (const state of ['normal', 'focused', 'pressed', 'toggled', 'disabled']) {
  const hot = state === 'focused', down = state === 'pressed', on = state === 'toggled';
  const off = state === 'disabled', selected = down || on;
  const line = off ? '#514958' : hot ? gold : selected ? blue : light;
  const fill = off ? plum : hot ? '#514357' : down ? '#253e5c' : on ? ocean : '#373042';
  const text = off ? edge : hot ? gold : selected ? cream : '#e3c896';
  const name = id => id + '-' + state;
  box(name('button'), plate(fill, line, down ? ink : hot ? '#806078' : on ? '#4875a5' : '#51485b', ink));
  box(name('field'), plate(base, hot || selected ? blue : edge, ink, base));
  box(name('border'), plate(clear, hot ? blue : '#514958', clear, clear, [2,1]));
  box(name('focus'), plate(clear, blue, clear, clear, [2,1]));
  box(name('popup'), plate('#362f41', '#75627a', '#51485b', base, [3,1,1]));
  box(name('tab'), (x,y,n) => {
    if (selected && y >= n-2) return gold;
    return plate(selected ? ocean : hot ? raised : base, hot ? light : edge)(x,y,n);
  });
  box(name('header'), (x,y,n) => y === n-1 || x === n-1 ? edge : hot ? '#494054' : '#373042');
  box(name('item'), (x,y,n) => {
    if (off || state === 'normal') return clear;
    if (x < 2 && y >= 2 && y < n-2) return hot ? gold : blue;
    return plate(hot ? '#48435c' : ocean, hot ? '#615672' : '#4875a5', undefined, undefined, 1)(x,y,n);
  }, 2);
  box(name('track'), plate(on ? ocean : base, ink, on ? blue : plum, base, 1), 2);
  box(name('meter'), off
    ? plate('#75627a', edge, '#ac9db0', edge, 1)
    : plate(mint, '#0b8a8f', '#92f3d3', '#0b8a8f', 1), 2);
  box(name('scroll'), plate(hot || selected ? gold : light, plum, hot ? cream : '#ac9db0', edge, 1, 1));
  element(name('surface'), 2, 2, solid(plum));
  element(name('thumb'), 16, 16, (x,y) =>
    plate(off ? light : hot || selected ? gold : blue, ink, off ? light : cream, off ? edge : ocean, 3)(x,y,16));

  for (const kind of ['check','radio']) {
    for (const mark of ['', '-checked', '-tristate']) {
      element(name(kind + mark), 16, 16, (x,y) => {
        const a = Math.min(x,15-x), b = Math.min(y,15-y);
        if (mark) {
          const accent = off ? light : gold;
          if (kind === 'radio' && a >= 4 && b >= 4 && a+b >= 10) return y < 6 && !off ? cream : accent;
          if (kind === 'check' && mark === '-tristate' && a >= 4 && b >= 7) return accent;
          const tick = x <= 6 ? x + 4 : 16 - x;
          if (kind === 'check' && mark === '-checked' && x >= 3 && x <= 12 && Math.abs(y-tick) <= 1)
            return y < tick && !off ? cream : accent;
        }
        if (kind === 'radio') {
          const cuts = [5,3,2,1,1];
          if (a < (cuts[b] ?? 0)) return clear;
          if (a === (cuts[b] ?? 0) || b === (cuts[a] ?? 0)) return line;
          return base;
        }
        return plate(base, line, ink)(x,y,16);
      });
    }
  }
  for (const dir of ['up','down','left','right']) {
    const rows = ['..........','..........','.##....##.','.###..###.','..######..','...####...','....##....','..........','..........','..........'];
    for (const id of ['arrow','spin']) {
      element(name(id+'-'+dir),10,10,(x,y)=>{
        if (dir === 'left' || dir === 'right') [x,y] = [y,x];
        return rows[dir === 'up' || dir === 'left' ? 9-y : y][x] === '#' ? text : clear;
      });
    }
  }
  for (const op of ['plus','minus']) {
    element(name('tree-'+op),12,12,(x,y) =>
      (x>=2 && x<=9 && (y===5 || y===6)) || (op==='plus' && y>=2 && y<=9 && (x===5 || x===6)) ? text : clear);
  }
  sprite(name('tab-close'), cross, {'#':hot?'#f68181':text});
}

// Kvantum tiles the focus outline without a state suffix.
frame('focus', 4, (x,y,n) => {
  const a = Math.min(x,n-1-x), b = Math.min(y,n-1-y);
  return (a < 2 && y % 4 === 1 || b < 2 && x % 4 === 1) ? blue : clear;
}, 4, '');
const controls = {
  close: cross,
  minimize: ['........','........','........','........','........','........','########','########'],
  maximize: ['########','########','#......#','#......#','#......#','#......#','#......#','########'],
  restore: ['..######','..######','..#....#','######.#','######.#','#....###','#....#..','######..'],
  shade: ['########','########','........','........','........','........','........','........'],
  menu: ['........','########','........','........','########','........','........','########'],
};
for (const [state, color] of Object.entries({normal:cream, focused:gold, pressed:blue, disabled:'#b9adbf'})) {
  for (const [action, rows] of Object.entries(controls)) {
    element('mdi-'+action+'-'+state,12,12,(x,y) =>
      rows[y-2]?.[x-2] === '#' ? (action === 'close' && state === 'focused' ? '#f68181' : color) : clear);
  }
  element('splitter-grip-'+state,6,16,(x,y) =>
    x >= 2 && x <= 3 && y % 5 >= 2 && y % 5 <= 3 ? (state === 'normal' ? light : color) : clear);
}
element('menuitem-separator',8,7,(_,y)=>y===3 ? edge : clear);
element('header-separator',4,8,x=>x===3 ? edge : clear);
element('toolbar-separator',5,12,x=>x===2 ? edge : clear);
for (const state of ['normal', 'focused', 'pressed', 'toggled', 'disabled']) {
  const color = state === 'focused' ? gold : light;
  element('resize-grip-'+state, 16, 16, (x,y) =>
    x%4 < 2 && y%4 < 2 && x+y >= 16 ? color : clear);
}
writeSheet(fileURLToPath(new URL('../kde/Kvantum/PixoraDusk/', import.meta.url)), 'PixoraDusk');
