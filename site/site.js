const scene = document.querySelector('#scene');
const screenLink = document.querySelector('.screen');
for (const group of document.querySelectorAll('[role=group]')) {
  for (const button of group.querySelectorAll('button')) {
    button.addEventListener('click', () => {
      group.querySelector('[aria-pressed=true]').setAttribute('aria-pressed', 'false');
      button.setAttribute('aria-pressed', 'true');
      const { phase, view } = button.dataset;
      if (phase) {
        scene.src = phase + '.png';
        scene.alt = 'Mountain lake · ' + button.textContent;
      } else {
        screenLink.href = screenLink.firstElementChild.src = view + '.png';
        screenLink.firstElementChild.alt = 'Pixora Dusk · ' + button.textContent;
      }
    });
  }
}

const search = document.querySelector('input');
const category = document.querySelector('select');
const grid = document.querySelector('#grid');
const more = document.querySelector('#more');
const labels = {apps:'Applications',actions:'Actions',places:'Places',mimetypes:'File types',
  devices:'Devices',status:'Status','distributor-logo':'Distributions'};
for (const key of [...new Set(icons.map(icon => icon.category))].sort()) {
  category.add(new Option(labels[key] || key, key));
}

let matches;
function showMore() {
  const offset = grid.childElementCount;
  for (const icon of matches.slice(offset, offset + 48)) {
    const link = document.createElement('a');
    link.href = 'https://github.com/RaptusBlaze/pixora-dusk/blob/main/pixora/scalable/' + icon.source;
    const image = new Image(48, 48);
    image.src = icon.src;
    image.alt = '';
    image.loading = 'lazy';
    link.title = [icon.name, ...icon.aliases].join(' · ');
    link.append(image, icon.name);
    grid.append(link);
  }
  more.hidden = grid.childElementCount >= matches.length;
}

function filter() {
  const terms = search.value.toLowerCase().trim().split(/\s+/);
  matches = icons.filter(icon => {
    if (category.value && category.value !== icon.category) return false;
    const names = [icon.name, ...icon.aliases].join(' ').toLowerCase();
    return terms.every(term => names.includes(term) || (term === 'wifi' && names.includes('wireless')));
  });
  document.querySelector('#count').textContent = matches.length
    ? matches.length + (matches.length === 1 ? ' design' : ' designs') : 'No matches. Try another name or category.';
  grid.replaceChildren();
  showMore();
}

more.addEventListener('click', showMore);
search.addEventListener('input', filter);
category.addEventListener('change', filter);
filter();
