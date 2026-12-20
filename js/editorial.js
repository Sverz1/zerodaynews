// Time-limited decisions tied to a specific source, product and exact vendor URL.
// Rebuilding data.js cannot turn a guessed reference or a high score into urgency.
window.newsReview = (() => {
  const cisco = 'https://sec.cloudapps.cisco.com/security/center/content/CiscoSecurityAdvisory/cisco-sa-asaftd-vpn-rce-r4rHZ4QV';
  const decisions = [
    {
      code: 'CVE-2026-131524', items: ['6ecc243f','d790391e','8688e33e'], vendor: 'cisco',
      product: 'ASA / FTD', date: '2026-12-16', until: '2026-12-23', evidence: cisco,
      targets: { advisory: cisco }, observed: true,
      reason: ['Cisco conferma attacchi in corso e raccomanda di aggiornare. Non indica soluzioni temporanee.',
        'Cisco confirms active exploitation and recommends upgrading. No workaround is available.']
    },
    {
      code: 'CVE-2025-29927', items: ['cdc154d0'], vendor: 'vercel',
      product: 'Next.js', date: '2026-12-16', until: '2026-12-19',
      release: 'https://github.com/vercel/next.js/releases/tag/v15.2.3',
      evidence: 'https://www.cisa.gov/known-exploited-vulnerabilities-catalog',
      targets: {
        patch: 'https://github.com/vercel/next.js/commit/52a078da3884efe6501613c7834a3d02a91676d2',
        advisory: 'https://github.com/vercel/next.js/security/advisories/GHSA-f82v-jwr5-mffw'
      }, observed: true,
      reason: ['CISA ha documentato attacchi e fissato il 19 dicembre come scadenza per le agenzie federali statunitensi interessate.',
        'CISA reports active exploitation. Affected US federal agencies have a December 19 remediation deadline.']
    }
  ];
  return (item, now = new Date()) => {
    const day = now.toISOString().slice(0, 10);
    const review = decisions.find(d => d.items.includes(item.id) && d.vendor === item.vendor?.id &&
      item.cve?.includes(d.code));
    const urgent = review && day >= review.date && day <= review.until && !item.superseded;
    const target = urgent && ['patch','hotfix','advisory'].map(kind =>
      item.fixes?.find(f => f.kind === kind && f.url && f.url === review.targets[kind])).find(Boolean);
    const reported = item.id === '3dfd5293' && item.cve?.includes('CVE-2026-145930') &&
      item.url === 'https://thehackernews.com/2026/12/new-linux-dirty-wrap-exploit-lets.html';
    return { urgent: urgent && review, target, reported: !!reported, observed: item.source === 'kev' || !!review?.observed };
  };
})();

