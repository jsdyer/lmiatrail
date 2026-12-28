import {setupComparison} from './comparison.mjs';
import {decode, formatPeriod, matches, regionLabel, dimensions, groupName, quarterTotals, rank, orderedRows} from './model.mjs?v=trail';
const comparison = setupComparison();
const byId = id => document.getElementById(id);
const count = new Intl.NumberFormat('en-CA');
const node = (tag, text) => Object.assign(document.createElement(tag), {textContent:text});
const cache = new Map();
let active, ordered=[], rankLimit=10;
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
function orderRecords() {
  const order=byId('order').value;
  if (order==='positions') active.delete('order');
  else active.set('order', order);
  ordered=orderedRows(results, order);
  shown=0;
  byId('matches').replaceChildren();
  more();
}
function more() {
  const fragment=document.createDocumentFragment();
  for (const row of ordered.slice(shown, shown+25)) {
    const article=node('article','');
    const title=node('h3','');
    const params=new URLSearchParams({quarter:'all','only-employer':row.employer, group:'occupation'});
    if (byId('order').value!=='positions') params.set('order', byId('order').value);
    const employerLink=link('#'+params,row.employer);
    employerLink.title='Show this employer name across all quarters';
    title.append(employerLink);
    article.append(title,node('strong',count.format(row.positions) + (row.positions === 1 ? ' approved position':' approved positions')),
      node('p',row.address + ' · ' + regionLabel(row.province)),
      node('p',row.title + (row.noc ? ' (NOC '+row.noc+')' : '') + ' · '+row.stream),
      node('p',formatPeriod(row.quarter)+' · Approved LMIAs in this row: '+count.format(row.lmias)));
    const sheet=index.quarters.find(entry=>entry.quarter===row.quarter);
    const evidence=node('p','');
    evidence.append(link(sheet.url,formatPeriod(row.quarter)+' workbook (XLSX)'));
    if (row.noc) evidence.append(' · ',link('/wagewindow/?noc='+row.noc,'Compare wages for this occupation'));
    article.append(evidence);
    fragment.append(article);
  }
  byId('matches').append(fragment);
  shown=Math.min(shown+25,results.length);
  byId('more').hidden=shown>=results.length;
}
function selection(changes) {
  const params = new URLSearchParams(active);
  for (const [key,value] of Object.entries(changes)) {
    if (value === null) params.delete(key);
    else params.set(key,value);
  }
  return '#'+params;
}
function visit(hash) {
  if (location.hash!==hash) history.pushState(null,'',hash);
  loadPreset();
  byId('status').focus();
  byId('status').scrollIntoView({block:'start'});
}
function measure(value, high, kind) {
  const line=node('span',''),track=node('span',''),fill=node('span','');
  line.className='measure '+kind;
  track.className='track';
  track.setAttribute('aria-hidden','true');
  fill.style.width=(100*value/high)+'%';
  track.append(fill);
  const number=node('strong',count.format(value)),unit=node('span',kind==='positions'?' approved positions':' positive LMIAs');
  unit.className='sr';
  number.append(unit);
  line.append(track,number);
  return line;
}
function drawTrend(entries) {
  const pairs=quarterTotals(results,entries.map(e=>e.quarter));
  const high=Math.max(1,...pairs.map(q=>Math.max(q.positions,q.lmias)));
  const chart=node('div','');
  chart.className='chart';
  const legend=node('div','');
  legend.className='legend';
  legend.append(node('span','Approved positions'),node('span','Positive LMIAs'));
  chart.append(node('h2','Approvals by decision quarter'),legend);
  for (const q of pairs) {
    const drill=q.rows && entries.length>1;
    const row=drill ? link(selection({quarter:q.quarter}),'') : node('div','');
    row.className='pair';
    row.append(node('b',formatPeriod(q.quarter)));
    const bars=node('span',q.rows ? '' : 'No matching published rows');
    if (q.rows) bars.append(measure(q.positions,high,'positions'),measure(q.lmias,high,'lmias'));
    row.append(bars);
    chart.append(row);
  }
  const note=node('p','Each bar starts at zero on the same scale. One assessment can cover several positions. Counts sum the matching ESDC rows. ');
  if (entries.length===1 && index.quarters.length>1) note.append(link(selection({quarter:'all'}),'Compare all available quarters'));
  else note.append('Choose a quarter with matching rows to narrow the results.');
  byId('trend').replaceChildren(chart,note);
}
function drawRank() {
  const key=byId('dimension').value;
  const groups=rank(results,key);
  const page=groups.slice(0,rankLimit);
  const highest=Math.max(1,groups[0]?.[1] || 0);
  const total=results.reduce((n,r)=>n+r.positions,0);
  const note={
    employer:'Identical published names are grouped. Spelling variants and franchise names can appear separately.',
    occupation:'Occupations use the published title and code where available.',
    region:'Locations follow business addresses, which may differ from worksites.',
    stream:'Streams follow the program labels in the workbooks.'
  };
  byId('rank-note').textContent='Showing '+count.format(page.length)+' of '+count.format(groups.length)+' groups, ranked by approved positions. '+note[key]+' Choose a name to narrow the results.';
  const list=byId('ranked');
  list.replaceChildren();
  for (const [name,n] of page) {
    const item=link(selection({['only-'+key]:name}),'');
    item.className='rank';
    item.append(node('span',name),measure(n,highest,'positions'));
    if (total) item.append(node('small',(100*n/total).toFixed(1)+'%'));
    list.append(item);
  }
  const summary=node('p','Percentages use all '+count.format(total)+' matching positions. Each bar starts at zero and the largest group fills its track.');
  list.append(summary);
  byId('expand').hidden=groups.length<=rankLimit;
}
function showSelection() {
  const container=byId('applied');
  const code=active.get('noc');
  const occupation=code && (results.length ? results[0].title+' (NOC '+code+')' : 'NOC '+code);
  const terms=[active.get('q'),occupation,active.get('province')].filter(Boolean);
  if (active.has('only-employer')) terms.unshift(active.get('only-employer'));
  const title=node('p',terms.join(' · ') || 'All business locations');
  container.replaceChildren(title);
  for (const [key,label] of dimensions) {
    const name=active.get('only-'+key);
    if (name) container.append(link(selection({['only-'+key]:null}),'Remove '+label.toLowerCase()+' filter “'+name+'”'));
  }
  const edit=node('button','Edit search');
  edit.type='button';
  edit.onclick=()=>byId('terms').focus();
  const back=link(comparison.hash,'Compare occupations');
  container.append(link('#quarter=all','Start over with Canada'),edit,back);
  if (results.length) {
    const skip=node('button','Go to employer records');
    skip.type='button';
    skip.onclick=()=>byId('records').focus();
    container.append(skip);
  }
}
async function search(params) {
  const token=++sequence;
  active=params;
  const terms=params.get('q') || '',province=params.get('province') || '',quarter=params.get('quarter'),noc=params.get('noc') || '';
  const entries=index.quarters.filter(entry => quarter==='all' || quarter===entry.quarter);
  byId('national').hidden=true;
  byId('analysis').hidden=true;
  byId('status').textContent='Loading the selected records…';
  byId('matches').replaceChildren(); byId('more').hidden=true;
  try {
    const batches=await Promise.all(entries.map(loadQuarter));
    if (token!==sequence) return;
    const filters=[...dimensions.keys()].filter(key=>params.has('only-'+key));
    results=matches(batches.flat(),{terms,province,noc}).filter(row=>
      filters.every(key=>groupName(row,key)===params.get('only-'+key)));
    shown=0;
    rankLimit=10;
    const total=results.reduce((sum,row)=>sum+row.positions,0);
    const periods=quarter==='all' ? 'all available quarters ('+formatPeriod(entries[0].quarter)+' to '+formatPeriod(entries.at(-1).quarter)+')' : formatPeriod(quarter);
    byId('status').textContent=results.length ? count.format(results.length)+' matching rows · '+count.format(total)+' approved positions in '+periods+'.' :
      'No matching published rows in '+periods+'. Try a shorter employer name, remove a filter or choose all quarters.';
    showSelection();
    byId('trend').hidden=byId('records').hidden=document.querySelector('.ranking').hidden=!results.length;
    byId('order-label').hidden=byId('record-note').hidden=!results.length;
    if(results.length) {
      if (!dimensions.has(params.get('group'))) {
        const varying=[...dimensions.keys()].find(key=>results.some(row=>groupName(row,key)!==groupName(results[0],key)));
        byId('dimension').value=varying || 'occupation';
      }
      drawTrend(entries);
      drawRank();
      orderRecords();
    }
    byId('analysis').hidden=false;
  } catch {
    if(token===sequence) byId('status').textContent='The records could not be loaded. Try Search again, or use the published summaries below.';
  }
}
function loadPreset() {
  const params=new URLSearchParams(location.hash.slice(1));
  const lookup=['q','noc','province','quarter'].some(key=>params.has(key));
  byId('lookup').classList.toggle('searching',lookup);
  byId('contrast').hidden=lookup;
  if (!lookup) comparison.render(params);
  exactNoc=/^\d{5}$/.test(params.get('noc') || '') ? params.get('noc') : '';
  byId('terms').value=(params.get('q') || exactNoc).slice(0,180);
  const assign=(id,value,fallback)=>{const select=byId(id);select.value=value;if(select.selectedIndex<0)select.value=fallback;};
  assign('province',params.get('province') || '','');
  assign('order',params.get('order') || 'positions','positions');
  assign('quarter',params.get('quarter') || 'all','all');
  assign('dimension',params.get('group') || 'occupation','occupation');
  byId('filters').open=!!params.get('province') || byId('quarter').value!=='all';
  if(lookup) {
    if((params.get('quarter') && params.get('quarter')!==byId('quarter').value) || (params.get('province') && !byId('province').value)) {
      ++sequence;
      byId('analysis').hidden=byId('national').hidden=byId('more').hidden=true;
      byId('matches').replaceChildren();
      byId('status').textContent='This quarter or business location is unavailable. Choose filters above and search again.';
      return;
    }
    params.set('quarter',byId('quarter').value);
    if(!exactNoc) params.delete('noc');
    if(params.has('q')) params.set('q',byId('terms').value);
    search(params);
  } else {
    ++sequence;
    results=[];
    byId('matches').replaceChildren();
    byId('more').hidden=byId('analysis').hidden=true;
    byId('national').hidden=false;
    byId('status').textContent='';
  }
}
function submit(event) {
  event.preventDefault();
  const params=new URLSearchParams({quarter:byId('quarter').value});
  const terms=byId('terms').value.trim(),province=byId('province').value;
  if(byId('order').value!=='positions') params.set('order',byId('order').value);
  if(province) params.set('province',province);
  if(exactNoc) params.set('noc',exactNoc);
  else if(terms) params.set('q',terms);
  visit('#'+params);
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
    byId('search-form').addEventListener('submit',submit);
    for(const [key,label] of dimensions) addOption(byId('dimension'),key,label);
    byId('dimension').addEventListener('change',()=>{
      rankLimit=10;
      active.set('group',byId('dimension').value);
      history.replaceState(null,'','#'+active);
      drawRank();
    });
    byId('expand').addEventListener('click',()=>{
      rankLimit+=10;
      drawRank();
      byId('ranked').children[rankLimit-10]?.focus();
    });
    byId('terms').addEventListener('input',()=>{exactNoc='';});
    byId('order').addEventListener('change',()=>{
      orderRecords();
      history.replaceState(null,'','#'+active);
    });
    byId('more').addEventListener('click',more);
    byId('lookup').addEventListener('click',event=>{
      const a=event.target.closest('a[href^="#"]');
      if(!a || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      if (a.hash.startsWith('#pair=')) {
        history.pushState(null,'',a.hash);
        loadPreset();
        byId('when').focus();
        byId('contrast').scrollIntoView({block:'nearest'});
      } else visit(a.hash);
    });
    window.addEventListener('hashchange',loadPreset);
    loadPreset();
    if (new URLSearchParams(location.hash.slice(1)).has('quarter')) {
      byId('status').scrollIntoView({block:'start'});
    }
  } catch {
    byId('status').textContent='The search index could not load. Browse published summaries below or reload to retry.';
  }
}
comparison.render(new URLSearchParams(location.hash.slice(1)));
init();
