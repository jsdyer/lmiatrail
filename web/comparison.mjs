// The opening example has its own fragment keys. Existing lookup links use quarter and noc.
const get = id => document.getElementById(id);
const format = value => value.toLocaleString('en-CA');

export function comparisonState(params, {config, jobs, periods}) {
  const preset = params.get('pair');
  const custom = (preset || '').split('-');
  const chosen = Object.hasOwn(config.pairs,preset) ? preset :
    custom.length === 2 && custom[0] !== custom[1] && custom.every(c => Object.hasOwn(jobs,c))
      ? preset : Object.keys(config.pairs)[0];
  const codes = config.pairs[chosen] || custom;
  const key = Object.hasOwn(periods,params.get('when')) ? params.get('when') : config.quarter;
  const metric = params.get('count') === 'lmias' ? 0 : 1;
  const rows = codes.map(code => ({code, name:jobs[code].title, values:jobs[code].totals[key]}));
  const high = Math.max(1,...rows.map(row => row.values?.[metric] || 0));
  const tie = rows.every(r => r.values) && rows[0].values[0] === rows[1].values[0];
  const n = rows[0].values?.[0];
  const heading = metric === 0 ? 'How many positive LMIAs?' : tie ?
    format(n) + (n === 1 ? ' approval' : ' approvals') + ' each. How many positions?' : 'How many positions were approved?';
  const hash = new URLSearchParams({pair:chosen,when:key});
  if (metric === 0) hash.set('count','lmias');
  return {chosen,codes,key,metric,heading,hash:'#'+hash,rows:rows.map(row => ({
    ...row, percentage:row.values ? 100 * row.values[metric]/high : 0
  }))};
}

export function setupComparison() {
  const data = JSON.parse(get('comparison-data').textContent);
  const {config, jobs, periods} = data;
  const choices = Object.keys(config.pairs);
  const period = get('when'), pickers = [get('job-one'),get('job-two')];
  let state;

  function line(row) {
    const el = document.createElement('a');
    const params = new URLSearchParams({quarter:state.key,noc:row.code,group:'employer'});
    el.href = '#'+params;
    el.className = 'job-line';
    const [lmias,positions] = row.values || [];
    const name = document.createElement('span');
    name.textContent = row.name;
    const total = document.createElement('strong');
    total.textContent = row.values ? format(row.values[state.metric]) : '—';
    const bar = document.createElement('i');
    bar.setAttribute('aria-hidden','true');
    bar.style.setProperty('--share',row.percentage+'%');
    const description = document.createElement('small');
    const value = !row.values ? 'No published row' : state.metric ?
      format(lmias) + (lmias===1 ? ' positive LMIA' : ' positive LMIAs') :
      format(positions) + (positions===1 ? ' approved position' : ' approved positions');
    description.textContent = value + ' · NOC ' + row.code + ' · See records →';
    const spoken = state.metric
      ? total.textContent + ' approved positions, ' + value
      : total.textContent + ' positive LMIAs, ' + value;
    el.setAttribute('aria-label', [row.name, 'NOC '+row.code, periods[state.key].period,
      row.values ? spoken : value, 'See records'].join(', '));
    el.append(name,total,bar,description);
    return el;
  }
  function render(params, write = false) {
    state = comparisonState(params,data);
    get('compare-question').textContent = state.heading;
    get('job-bars').replaceChildren(...state.rows.map(line));
    get('switch-count').textContent = state.metric ? 'Show approvals' : 'Show positions';
    get('source-file').href = periods[state.key].url;
    get('job-math').replaceChildren(...state.rows.map(row => {
      const p = document.createElement('span');
      p.textContent = row.code + ' · ' + (row.values ?
        format(row.values[2]) + (row.values[2]===1 ? ' row' : ' rows') + ' · ' +
        format(row.values[0]) + (row.values[0]===1 ? ' positive LMIA' : ' positive LMIAs') + ' · ' +
        format(row.values[1]) + (row.values[1]===1 ? ' position' : ' positions') :
        'No matching published row.');
      return p;
    }));
    period.value = state.key;
    if (pickers[0].length) {
      pickers.forEach((picker,i) => {
        picker.value = state.codes[i];
        for (const option of picker.options) option.disabled = option.value === state.codes[1-i];
      });
    }
    if (write) history.replaceState(null,'',state.hash);
  }
  function change(key,value) {
    const params = new URLSearchParams(state.hash.slice(1));
    params.set(key,value);
    render(params,true);
  }
  for (const [key,entry] of Object.entries(periods).reverse()) period.add(new Option(entry.period,key));
  period.onchange = () => change('when',period.value);
  get('another').onclick = () => change('pair',choices[(choices.indexOf(state.chosen)+1)%choices.length]);
  get('switch-count').onclick = () => change('count',state.metric?'lmias':'positions');
  get('choose-jobs').ontoggle = () => {
    if (!get('choose-jobs').open || pickers[0].length) return;
    const items = Object.entries(jobs).sort((a,b) => a[1].title.localeCompare(b[1].title,'en-CA'));
    for (const picker of pickers) {
      picker.replaceChildren(...items.map(([code,job]) => new Option(job.title+' · '+code,code)));
      picker.onchange = () => change('pair',pickers.map(el => el.value).join('-'));
    }
    render(new URLSearchParams(state.hash.slice(1)));
  };
  get('period-text').hidden = true;
  period.hidden = get('choose-jobs').hidden = get('compare-actions').hidden = false;
  get('another').hidden = choices.length < 2;
  return {render, get hash() { return state.hash; }};
}
