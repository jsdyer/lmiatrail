import {decode, formatPeriod, matches, regionLabel} from './model.mjs';
const byId = id => document.getElementById(id);
const count = new Intl.NumberFormat('en-CA');
const node = (tag, text) => Object.assign(document.createElement(tag), {textContent:text});
const cache = new Map();
let index, results = [], shown = 0, sequence = 0, exactNoc = '';

function addOption(select, value, text) { select.add(new Option(text, value)); }
function link(url, text) { const a=node('a',text); a.href=url; return a; }
async function getJson(path) {
  const response = await fetch(new URL(path, import.meta.url));
  if (!response.ok) throw new Error('Snapshot unavailable');
  return response.json();
}
function loadQuarter(entry) {
  if (!cache.has(entry.quarter)) {
    cache.set(entry.quarter, getJson('./data/' + entry.quarter + '.json?v=' + entry.records_sha256.slice(0,16))
      .then(data => decode(data, entry.quarter))
      .catch(error => {cache.delete(entry.quarter); throw error;}));
  }
  return cache.get(entry.quarter);
}
function more() {
  const fragment=document.createDocumentFragment();
  for (const row of results.slice(shown, shown+25)) {
    const article=node('article','');
    article.append(node('h3',row.employer),node('strong',count.format(row.positions) + (row.positions === 1 ? ' approved position':' approved positions')),
      node('p',row.address + ' · ' + regionLabel(row.province)),
      node('p',row.title + (row.noc ? ' (NOC '+row.noc+')' : '') + ' · '+row.stream),
      node('p',formatPeriod(row.quarter)+' · Approved LMIAs in this row: '+count.format(row.lmias)));
    if (row.noc) article.append(link('/wagewindow/?noc='+row.noc,'Compare wages for this occupation'));
    fragment.append(article);
  }
  byId('matches').append(fragment);
  shown=Math.min(shown+25,results.length);
  byId('more').hidden=shown>=results.length;
}
async function search() {
  const token=++sequence;
  const terms=byId('terms').value.trim(),province=byId('province').value,quarter=byId('quarter').value,noc=exactNoc;
  const params=new URLSearchParams({quarter});
  if (province) params.set('province',province);
  if (terms) params.set('q',terms);
  if (noc) params.set('noc',noc);
  history.replaceState(null,'','#'+params);
  const entries=index.quarters.filter(entry => quarter==='all' || quarter===entry.quarter);
  byId('status').textContent='Loading the selected records…';
  byId('matches').replaceChildren(); byId('more').hidden=true;
  try {
    const batches=await Promise.all(entries.map(loadQuarter));
    if (token!==sequence) return;
    results=matches(batches.flat(),{terms,province,noc});
    shown=0;
    const total=results.reduce((sum,row)=>sum+row.positions,0);
    const periods=quarter==='all' ? 'all available quarters' : formatPeriod(quarter);
    byId('status').textContent=results.length ? count.format(results.length)+' matching rows · '+count.format(total)+' approved positions in '+periods+'. Largest position counts first.' :
      'No matching published rows in '+periods+'. Try a shorter employer name, remove a filter or choose all quarters.';
    more();
  } catch {
    if(token===sequence) byId('status').textContent='The records could not be loaded. Try Search records again, or use the published summaries below.';
  }
}
function loadPreset() {
  const params=new URLSearchParams(location.hash.slice(1));
  byId('terms').value=(params.get('q') || params.get('noc') || '').slice(0,180);
  exactNoc=/^\d{5}$/.test(params.get('noc') || '') ? params.get('noc') : '';
  const assign=(id,value,fallback)=>{const select=byId(id);select.value=value;if(select.selectedIndex<0)select.value=fallback;};
  assign('province',params.get('province') || '','');
  assign('quarter',params.get('quarter') || index.quarters.at(-1).quarter,index.quarters.at(-1).quarter);
  if(['q','noc','province','quarter'].some(key=>params.has(key))) search();
  else {
    ++sequence;
    results=[];
    byId('matches').replaceChildren();
    byId('more').hidden=true;
    byId('status').textContent='Choose an employer, place or occupation, or browse a published summary below.';
  }
}
async function init() {
  try {
    index=await getJson('./data/index.json');
    byId('quarter').replaceChildren();
    for(const entry of [...index.quarters].reverse()) addOption(byId('quarter'),entry.quarter,formatPeriod(entry.quarter));
    addOption(byId('quarter'),'all','All available quarters');
    for(const region of index.regions) addOption(byId('province'),region,regionLabel(region));
    const sources=byId('source-links');
    for(const entry of index.quarters) sources.append(link(entry.url,formatPeriod(entry.quarter)+' XLSX'),document.createTextNode(' '));
    byId('search').disabled=false;
    byId('search-form').addEventListener('submit',event=>{event.preventDefault();search();});
    byId('terms').addEventListener('input',()=>{exactNoc='';});
    byId('more').addEventListener('click',more);
    for(const example of document.querySelectorAll('.examples a')) example.addEventListener('click',event=>{
      if(event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      if(location.hash!==example.hash) history.pushState(null,'',example.hash);
      loadPreset();
      byId('status').focus();
      byId('status').scrollIntoView({block:'start'});
    });
    window.addEventListener('hashchange',loadPreset);
    loadPreset();
  } catch {
    byId('status').textContent='The search index could not load. Browse published summaries below or reload to retry.';
  }
}
init();
