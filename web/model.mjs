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
