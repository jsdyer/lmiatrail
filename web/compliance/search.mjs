const $ = id => document.getElementById(id);
const official = 'https://www.canada.ca/en/immigration-refugees-citizenship/services/work-canada/employers-non-compliant.html';
const query = $('query'), matches = $('matches'), more = $('more');
function append(parent, tag, value) {
  const el = document.createElement(tag);
  el.textContent = value;
  parent.append(el);
  return el;
}
function fold(value) {
  return value.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().trim();
}
async function start() {
  const response = await fetch('../data/compliance.json');
  if (!response.ok) throw new Error('Source unavailable');
  const snapshot = await response.json();
  const records = snapshot.rows.map(row => ({row, text: fold([row.operating,row.legal,row.location].join(' '))}));
  let found = [], shown = 0;
  function display() {
    for (const {row} of found.slice(shown, shown + 20)) {
      const card = append(matches, 'article', '');
      append(card, 'h2', row.operating);
      append(card, 'p', 'Legal name · ' + row.legal + ' — ' + row.location);
      append(card, 'p', 'Final decision · ' + row.decision + (row.day ? '' : ' (as printed in the source)'));
      append(card, 'p', 'Penalty · ' + row.penalty);
      append(card, 'p', 'IRCC status at snapshot · ' + row.status);
      const p = append(card, 'p', '');
      for (const code of row.reasons) {
        const a = append(p, 'a', 'Reason ' + code);
        a.href = official + '#list' + code;
        p.append(' ');
      }
      if (!row.reasons.length) append(p, 'a', 'See IRCC’s footnote for this historical record').href = official + '#fn*';
    }
    shown = Math.min(shown + 20, found.length);
    more.hidden = shown >= found.length;
    $('status').textContent = found.length ? 'Showing ' + shown + ' of ' + found.length + ' published decisions.' :
      'No matching decision in this copy. Try a different spelling or search the legal name on IRCC’s official list.';
  }
  function search() {
    const terms = fold(query.value).split(/\s+/).filter(Boolean);
    found = records.filter(record => terms.every(term => record.text.includes(term)));
    shown = 0;
    matches.replaceChildren();
    display();
  }
  $('find').addEventListener('submit', event => {event.preventDefault(); search();});
  more.addEventListener('click', display);
  search();
}
start().catch(() => { $('status').textContent = 'The saved list could not be loaded. The official IRCC list is linked below.'; });
