const scene = document.querySelector('#scene');
const screenLink = document.querySelector('.screen');
const profile = document.querySelector('#profile');
const search = document.querySelector('input');
const category = document.querySelector('select');
const grid = document.querySelector('#grid');
const more = document.querySelector('#more');
const labels = {
  apps: ['Applications', 'Anwendungen'], actions: ['Actions', 'Aktionen'],
  places: ['Places', 'Orte'], mimetypes: ['File types', 'Dateitypen'],
  devices: ['Devices', 'Geräte'], status: ['Status', 'Status'],
  'distributor-logo': ['Distributions', 'Distributionen']
};
for (const key of [...new Set(icons.map(icon => icon.category))].sort()) {
  const [en, de] = labels[key] || [key, key];
  const option = new Option(en, key);
  option.dataset.de = de;
  category.add(option);
}

// Store the English originals once. Switching languages preserves focus and selections.
const translations = [];
for (const [attribute, property] of [['data-de', 'textContent'], ['data-aria-de', 'aria-label'],
                                     ['data-placeholder-de', 'placeholder']]) {
  for (const element of document.querySelectorAll('[' + attribute + ']')) {
    const english = property === 'textContent' ? element.textContent : element.getAttribute(property);
    translations.push(language => {
      const text = language === 'de' ? element.getAttribute(attribute) : english;
      if (property === 'textContent') element.textContent = text;
      else element.setAttribute(property, text);
    });
  }
}

function initialLanguage() {
  try {
    const saved = localStorage.getItem('pixora-language');
    if (saved === 'de' || saved === 'en') return saved;
  } catch { /* Storage can be disabled or unavailable on file://. */ }
  for (const lang of navigator.languages || [navigator.language]) {
    const code = lang.toLowerCase().split('-')[0];
    if (code === 'de' || code === 'en') return code;
  }
  return 'en';
}

function local(en, de) {
  return document.documentElement.lang === 'de' ? de : en;
}

function setLanguage(language) {
  document.documentElement.lang = language;
  for (const translate of translations) translate(language);
  for (const button of document.querySelectorAll('[data-language]')) {
    button.setAttribute('aria-pressed', String(button.dataset.language === language));
  }
  updatePreviews();
  updateCount();
}

function phaseByTime() {
  const hour = new Date().getHours();
  return hour < 5 ? 'night' : hour < 9 ? 'dawn' : hour < 17 ? 'day' : hour < 21 ? 'dusk' : 'night';
}

function updatePreviews() {
  const phase = document.querySelector('[data-phase][aria-pressed=true]');
  const view = document.querySelector('[data-view][aria-pressed=true]');
  scene.src = phase.dataset.phase + '.png';
  scene.alt = local('Mountain lake', 'Bergsee') + ' · ' + phase.textContent;
  screenLink.href = screenLink.firstElementChild.src = view.dataset.view + '.png';
  screenLink.firstElementChild.alt = 'Pixora Dusk · ' + view.textContent;
  const mode = document.querySelector('[data-profile][aria-pressed=true]').dataset.profile;
  profile.dataset.mode = mode;
  const profiles = {
    classic: [phaseByTime(), local('Pixora Dusk · Local time · Pixora switcher', 'Pixora Dusk · Ortszeit · Pixora-Fensterwechsler')],
    minimal: ['dusk', local('Pixora Mint · Still dusk · Thumbnails', 'Pixora Mint · Stilles Abendbild · Vorschaubilder')],
    colorful: ['dawn', local('Pixora Ember · Animated dawn · Pixora switcher', 'Pixora Ember · Animierter Morgen · Pixora-Fensterwechsler')]
  };
  const [wallpaper, description] = profiles[mode];
  document.querySelector('#profile-scene').src = wallpaper + '.png';
  document.querySelector('#profile-description').textContent = description;
  for (const name of ['selection', 'focus']) {
    document.getElementById(name).textContent = getComputedStyle(profile).getPropertyValue('--' + name).trim();
  }
  const apps = [...profile.querySelectorAll('button')];
  const selected = apps.find(button => button.getAttribute('aria-pressed') === 'true');
  profile.querySelector('.active-window strong').textContent = selected.textContent;
  profile.querySelector('.active-window span').textContent = (apps.indexOf(selected) + 1) + ' / ' + apps.length;
}

for (const group of document.querySelectorAll('[role=group]')) {
  for (const button of group.querySelectorAll('button')) {
    button.addEventListener('click', () => {
      group.querySelector('[aria-pressed=true]').setAttribute('aria-pressed', 'false');
      button.setAttribute('aria-pressed', 'true');
      if (button.dataset.language) {
        setLanguage(button.dataset.language);
        try {
          localStorage.setItem('pixora-language', button.dataset.language);
        } catch { /* Use this choice for the current page only. */ }
      } else {
        updatePreviews();
      }
    });
  }
}
document.querySelector('a[href="#install"]').addEventListener('click', () => {
  document.querySelector('#install').open = true;
});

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

function updateCount() {
  document.querySelector('#count').textContent = matches.length
    ? matches.length + (matches.length === 1 ? local(' design', ' Motiv') : local(' designs', ' Motive'))
    : local('No matches. Try another name or category.', 'Kein Treffer. Probiere einen anderen Namen oder eine andere Kategorie.');
}

function filter() {
  const terms = search.value.toLowerCase().trim().split(/\s+/);
  matches = icons.filter(icon => {
    if (category.value && category.value !== icon.category) return false;
    const names = [icon.name, ...icon.aliases].join(' ').toLowerCase();
    return terms.every(term => names.includes(term) || (['wifi', 'wlan'].includes(term) && names.includes('wireless')));
  });
  updateCount();
  grid.replaceChildren();
  showMore();
}

more.addEventListener('click', showMore);
search.addEventListener('input', filter);
category.addEventListener('change', filter);
filter();
setLanguage(initialLanguage());
