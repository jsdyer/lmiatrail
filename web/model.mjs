export const externalRegion = 'Employers carrying on business in Canada with Head Office outside of Canada';
export const regionLabel = value => value === externalRegion ? 'Head office outside Canada' : value;
export const formatPeriod = value => value.replace('Q', ' Q');
export const fold = value => String(value).normalize('NFD').replace(/\p{M}/gu, '').toLocaleLowerCase('en-CA');
export function decode(payload, quarter) {
  return payload.records.map(([p, s, e, a, o, lmias, positions]) => {
    const [province, stream, employer, address, occupation] = [p,s,e,a,o].map((id, column) => payload.labels[column][id]);
    const match = /^(\d{5})\s*[-–]\s*(.+)$/.exec(occupation);
    const title = occupation === '(blank)' ? 'Occupation unspecified by ESDC' : match?.[2] || occupation;
    const search = fold([employer,address,occupation,province,stream].join(' '));
    return {province, stream, employer, address, noc:match?.[1], title, lmias, positions, quarter, search};
  });
}
export function matches(rows, {terms = '', province = '', noc = ''}) {
  const words = fold(terms).trim().split(/\s+/).filter(word => word && word !== 'noc');
  return rows.filter(row => (!province || row.province === province) && (!noc || row.noc === noc) &&
    words.every(word => row.search.includes(word)))
    .sort((a,b) => b.positions - a.positions || a.employer.localeCompare(b.employer,'en-CA') || b.quarter.localeCompare(a.quarter));
}

// A missing row in a downloaded workbook is distinct from an unavailable workbook.
export function quarterTotals(rows, periods) {
  const totals = new Map(periods.map(quarter => [quarter, {quarter, positions:0, lmias:0, rows:0}]));
  for (const row of rows) {
    const group = totals.get(row.quarter);
    if (!group) throw new Error('Unexpected quarter');
    group.positions += row.positions;
    group.lmias += row.lmias;
    group.rows++;
  }
  return [...totals.values()];
}

export const dimensions = new Map([
  ['occupation','Occupation'], ['employer','Employer name'],
  ['region','Business location'], ['stream','Program stream']
]);
export function groupName(row, dimension) {
  if (dimension === 'occupation') return row.noc ? row.title + ' ('+row.noc+')' : row.title;
  if (dimension === 'region') return regionLabel(row.province);
  if (dimension === 'employer' || dimension === 'stream') return row[dimension];
  throw new Error('Unknown grouping');
}
export function rank(rows, dimension) {
  const values = new Map();
  for (const row of rows) {
    const name = groupName(row, dimension);
    values.set(name, (values.get(name) || 0) + row.positions);
  }
  return [...values].sort(([a,n],[b,m]) => m-n || a.localeCompare(b,'en-CA'));
}

// Preserve the chart population and default tie breakers when sorting the visible records.
export function orderedRows(rows, order) {
  if (order === 'employer') {
    const names = new Intl.Collator('en-CA', {sensitivity:'base'});
    return [...rows].sort((a,b)=>names.compare(a.employer,b.employer));
  }
  if (order === 'quarter') return [...rows].sort((a,b)=>b.quarter.localeCompare(a.quarter));
  return rows;
}
