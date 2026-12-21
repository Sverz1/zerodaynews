// 0DayNews · OpenRouter prompt generator helpers
// Builds a focused meta-prompt for the configured OpenRouter model. The model
// returns the operational prompt that the reader can copy and run in an
// authorized lab or assessment scope.
(function(root) {
  'use strict';

  const MODES = ['fix', 'defense', 'identifyBreach', 'recovery', 'red', 'purple'];
  const MAX_POCS = 16;
  const MAX_FIXES = 12;
  const MAX_REFS = 8;

  const clean = (value, max=500) => {
    if (typeof value !== 'string') return '';
    return value.replace(/\s+/g, ' ').trim().slice(0, max);
  };

  function validUrl(raw) {
    if (typeof raw !== 'string') return '';
    try {
      const u = new URL(raw.trim());
      if (!/^https?:$/.test(u.protocol) || u.username || u.password) return '';
      if (u.href.length > 700) return '';
      return u.href;
    } catch {
      return '';
    }
  }

  function cveCodes(item) {
    return [...new Set((item?.cve || [])
      .filter(code => typeof code === 'string' && /^CVE-\d{4}-\d{4,}$/i.test(code.trim()))
      .map(code => code.trim().toUpperCase()))];
  }

  function compactContext(item, requestedCode, data, lang) {
    const codes = cveCodes(item);
    const selected = codes.includes(String(requestedCode || '').toUpperCase())
      ? String(requestedCode).toUpperCase()
      : (codes[0] || '');
    const cveRecords = codes.map(code => {
      const rec = data?.cves?.[code] || {};
      return {
        id: code,
        product: clean(rec.product, 120) || undefined,
        severity: clean(rec.severity, 30) || undefined,
        score: rec.score == null ? undefined : rec.score,
        advisory: validUrl(rec.url) || ('https://nvd.nist.gov/vuln/detail/' + code),
        selected: code === selected || undefined
      };
    });

    const seenFixes = new Set();
    const fixes = [];
    for (const ref of item?.fixes || []) {
      const url = validUrl(ref?.url);
      if (!url || seenFixes.has(url) || fixes.length >= MAX_FIXES) continue;
      seenFixes.add(url);
      fixes.push({
        kind: clean(ref.kind, 24) || undefined,
        label: clean(ref.label, 120) || undefined,
        cve: clean(ref.cve, 30) || undefined,
        product: clean(ref.product, 120) || undefined,
        url
      });
    }

    const seenRefs = new Set();
    const refs = [];
    for (const ref of item?.refs || []) {
      const url = validUrl(ref?.url);
      if (!url || seenFixes.has(url) || seenRefs.has(url) || refs.length >= MAX_REFS) continue;
      seenRefs.add(url);
      refs.push({label: clean(ref.label, 120) || undefined, url});
    }

    const seenPocs = new Set();
    const rawPocs = [];
    const pocSource = Array.isArray(item?.pocs) && item.pocs.length ? item.pocs : (item?.poc?.url ? [item.poc] : []);
    for (const poc of pocSource) {
      const url = validUrl(poc?.url);
      if (!url || seenPocs.has(url)) continue;
      seenPocs.add(url);
      rawPocs.push({
        repo: clean(poc.repo || poc.name, 180) || url.replace(/^https?:\/\/github\.com\//, ''),
        url,
        stars: Number.isFinite(Number(poc.stars)) ? Number(poc.stars) : undefined,
        cve: clean(poc.cve, 30) || undefined
      });
    }
    rawPocs.sort((a, b) => {
      const aMatch = selected && a.cve === selected ? 1 : 0;
      const bMatch = selected && b.cve === selected ? 1 : 0;
      if (aMatch !== bMatch) return bMatch - aMatch;
      return (b.stars || 0) - (a.stars || 0);
    });
    const pocs = rawPocs.slice(0, MAX_POCS);

    const sourceUrl = validUrl(item?.url);
    const summary = clean(lang === 'en' ? (item?.why_en || item?.why) : (item?.why || item?.why_en), 700);
    return {
      id: clean(item?.id, 80) || undefined,
      title: clean(lang === 'en' && item?.title_en ? item.title_en : item?.title, 260),
      summary: summary || undefined,
      date: clean(item?.date, 20) || undefined,
      source: clean(item?.source, 80) || undefined,
      sourceUrl: sourceUrl || undefined,
      vendor: clean(item?.vendor?.name, 120) || undefined,
      requestedCve: selected || undefined,
      cves: cveRecords,
      fixes,
      references: refs,
      pocs,
      pocTotal: rawPocs.length,
      pocsTruncated: rawPocs.length > pocs.length || undefined
    };
  }

  function systemPrompt(lang) {
    return [
      'You are a senior security operator and prompt engineer.',
      'Transform the supplied cybersecurity item into ONE operational prompt for a downstream AI agent that has terminal, browser, file and network tools in an explicitly authorized laboratory or assessment scope.',
      'Output only the operational prompt text. No preface, no explanation, no markdown fences.',
      'The output language must be ' + (lang === 'en' ? 'English' : 'Italian') + '.',
      'Do not invent CVE facts, affected or fixed versions, patch commands, endpoints, log schemas, vulnerability claims, or URLs. Use only the supplied facts and URLs. Mark anything that must be checked on the target as [DA VERIFICARE] or [TO VERIFY].',
      'Preserve every supplied official advisory, patch and public PoC URL exactly when relevant. Never invent GitHub links or claim a PoC works without auditing it.',
      'Make the prompt immediately executable: explicit phases, concrete commands or configuration placeholders, exact success/failure criteria, expected outputs, evidence capture, stop conditions and cleanup.',
      'Always require explicit authorization, target scope, time window, allowed techniques and emergency contact before any active test. Default to an isolated lab copy; never target third parties, production data, or destructive payloads.',
      'The downstream agent must report blockers honestly and distinguish verified facts from hypotheses.'
    ].join('\n');
  }

  function modeInstructions(kind, lang) {
    const it = lang !== 'en';
    const common = it
      ? 'Scrivi un prompt operativo completo, autocontenuto e pronto da copiare, con fasi numerate, comandi/placeholder concreti, criteri di successo e report finale.'
      : 'Write a complete, self-contained, ready-to-copy operational prompt with numbered phases, concrete commands/placeholders, success criteria and a final report.';
    const specs = {
      red: it
        ? [
            'Modalità RED TEAM: il modello a valle deve eseguire ricognizione a bassa rumorosità e uno sfruttamento ATTIVO, controllato e furtivo della vulnerabilità nel laboratorio autorizzato, con tecniche evasive e OPSEC, per dimostrare l\'esposizione e raccogliere evidenza riproducibile.',
            'Fasi obbligatorie: (1) gate autorizzazione e scope con target, prodotto/versione esatti, finestra, tecniche ammesse, contatto di stop; (2) fingerprint e verifica prerequisiti; (3) recupero e audit dei repository PoC pubblici forniti, pin del commit e scelta del percorso più affidabile; (4) setup del test isolato e exploit attivo con payload benigno/marker controllato; (5) prova concreta con output, richiesta/risposta, hash e timestamp UTC; (6) diagnosi dei fallimenti (non esposto, versione corretta, prerequisito mancante, WAF); (7) cleanup e report con impronta log attesa per il blue team.',
            'Consenti exploit attivo solo nel laboratorio confermato; vieta persistenza, DoS, esfiltrazione di dati reali, movimento laterale e bersagli di terzi. Includi stop condition e comandi di verifica puntuali.',
            'Usa i link PoC pubblici reali forniti; se non ce ne sono, dichiaralo e costruisci un validatore minimale e non distruttivo dal bollettino. Non inventare repository.'
          ].join(' ')
        : [
            'RED TEAM MODE: the downstream model must run low-noise checks and ACTIVE, controlled, stealthy exploitation of the vulnerability in the authorized lab with evasive tradecraft and OPSEC to prove exposure and capture reproducible evidence.',
            'Required phases: (1) authorization/scope gate with exact target, product/version, time window, allowed techniques and stop contact; (2) fingerprinting and prerequisite verification; (3) fetch and audit the supplied real public PoC repositories, pin commits and select the most reliable path; (4) isolated harness setup and active exploit with a benign controlled marker; (5) concrete proof with output, request/response, hash and UTC timestamp; (6) failure diagnosis (not exposed, patched version, missing prerequisite, WAF); (7) cleanup and report with expected blue-team log footprint.',
            'Allow active exploitation only in the confirmed lab; forbid persistence, DoS, real data exfiltration, lateral movement and third-party targets. Include precise stop conditions and verification commands.',
            'Use only the supplied real public PoC URLs; if none exist, state that and derive a minimal non-destructive validator from the advisory. Never invent repositories.'
          ].join(' '),
      fix: it
        ? [
            'Modalità FIX: il modello a valle deve applicare il fix ufficiale o la mitigazione e VERIFICARE che la vulnerabilità sia chiusa SENZA eseguire exploit o PoC attivi.',
            'Fasi obbligatorie: (1) gate autorizzazione e snapshot del sistema; (2) inventario e confronto con il bollettino ufficiale e la diff della patch usando solo versioni confermate o placeholder; (3) piano di patch/aggiornamento o mitigazione, backup, rollback e controlli di salute/regressione con comandi concreti; (4) applicazione del fix; (5) verifica di chiusura senza exploit tramite CLI locale, versione pacchetto/binario, presenza della modifica nella diff, configurazione, riavvio e health check; (6) log check per eventuali indicatori di compromissione preesistenti senza eseguire payload; (7) contenimento/IR se ci sono indicatori; (8) soluzione precisa e verificata con evidenza, rischi residui e rollback, dichiarando che non è stata eseguita validazione exploit.',
            'Usa solo link ufficiali, diff e fonti fornite; non inventare versioni corrette né comandi non supportati. Se il check non è conclusivo, dillo e fornisci il passo successivo.'
          ].join(' ')
        : [
            'FIX MODE: the downstream model must apply the official fix or mitigation and VERIFY that the vulnerability is closed WITHOUT executing any exploit or active PoC.',
            'Required phases: (1) authorization gate and system snapshot; (2) inventory and comparison with the official advisory and patch diff using only confirmed versions or placeholders; (3) patch/update or mitigation plan, backup, rollback and health/regression checks with concrete commands; (4) apply the fix; (5) verify closure without exploit using local CLI, package/binary version, diff/code presence, configuration validation, restart and health checks; (6) check logs for pre-existing breach indicators without running payloads; (7) containment/IR if indicators exist; (8) precise verified solution with evidence, residual risk and rollback, explicitly stating that no exploit validation was performed.',
            'Use only the supplied official links, patch diffs and sources; never invent fixed versions or unsupported commands. If the check is inconclusive, say so and give the next verification step.'
          ].join(' '),
      purple: it
        ? [
            'Modalità PURPLE TEAM (scudo e spada): il modello a valle deve eseguire un esercizio completo e attivo: sfruttare, rilevare, correggere e verificare che il fix regga.',
            'Fasi obbligatorie: (1) autorizzazione, scope e baseline del laboratorio; (2) spada: exploit attivo controllato con la PoC pubblica reale fornita e raccolta di evidenza riproducibile; (3) scudo: individuare e verificare la telemetria/log che rilevano l\'exploit, con query concrete e criteri di detection; (4) applicare il fix ufficiale o mitigazione con comandi/configurazione, backup e rollback; (5) re-exploit controllato per verificare se il fix regge; se l\'exploit funziona ancora, iterare la correzione; (6) ricontrollare i log per confermare detection e assenza di indicatori di breach prima/durante/dopo; (7) consegnare una soluzione puntuale, precisa e verificata con evidenza, test superati/falliti, gap di detection e rischi residui.',
            'Includi criteri go/no-go tra le fasi, cleanup, stop condition e uso esclusivo di link ufficiali e PoC reali forniti. Non inventare repository, versioni o comandi.'
          ].join(' ')
        : [
            'PURPLE TEAM MODE (sword and shield): the downstream model must run a full active exercise: exploit, detect, fix and verify that the fix holds.',
            'Required phases: (1) authorization, scope and lab baseline; (2) sword: active controlled exploit using the supplied real public PoC with reproducible evidence; (3) shield: identify and verify the logs/telemetry that detect the exploit with concrete queries and detection criteria; (4) apply the official fix or mitigation with commands/configuration, backup and rollback; (5) controlled re-exploit to test whether the fix holds, iterating if exploitation still works; (6) re-check logs to confirm detection and absence of breach indicators before/during/after; (7) deliver a precise, verified solution with evidence, passed/failed tests, detection gaps and residual risk.',
            'Include go/no-go gates between phases, cleanup, stop conditions and exclusive use of supplied official links and real PoC URLs. Never invent repositories, versions or commands.'
          ].join(' '),
      identifyBreach: it
        ? [
            'Modalità VERIFICA VIOLAZIONE: il modello a valle deve valutare se la vulnerabilità è stata sfruttata contro gli asset autorizzati, senza riprodurre lo sfruttamento.',
            'Fasi obbligatorie: (1) scope, autorizzazione, finestra temporale e fuso; (2) inventario e versioni esposte verificate; (3) fonti log e telemetria disponibili, query concrete, baseline e indicatori derivati dal bollettino e dalle PoC pubbliche fornite; (4) raccolta e conservazione delle evidenze; (5) distinzione tra sfruttamento segnalato pubblicamente, sospetto locale e compromissione confermata con livello di confidenza; (6) lacune di telemetria e criteri di escalation IR; (7) report con evidenze, ipotesi e dati mancanti.',
            'Non inventare eventi, percorsi, campi, date o indicatori; non usare payload o PoC e non modificare i sistemi.'
          ].join(' ')
        : [
            'BREACH ASSESSMENT MODE: the downstream model must assess whether the vulnerability was exploited against authorized assets without reproducing exploitation.',
            'Required phases: (1) scope, authorization, time window and timezone; (2) inventory and verified exposed versions; (3) available log sources and telemetry, concrete queries, baseline and indicators derived from the advisory and supplied public PoCs; (4) evidence collection and preservation; (5) separate publicly reported exploitation, local suspicion and confirmed compromise with confidence level; (6) telemetry gaps and IR escalation criteria; (7) report with evidence, hypotheses and missing data.',
            'Do not invent events, paths, fields, dates or indicators; do not use payloads or PoCs and do not modify systems.'
          ].join(' '),
      recovery: it
        ? [
            'Modalità RIPRISTINO: il modello a valle deve produrre un piano di recovery verificato, senza eseguirlo.',
            'Fasi obbligatorie: (1) scope, autorizzazione e inventario degli asset; (2) verifica di backup noti e integri, dipendenze e ordine di ripristino; (3) isolamento e conservazione delle evidenze se ci sono indicatori di incidente; (4) applicazione della correzione o mitigazione ufficiale prima della riapertura con comandi/placeholder; (5) test di funzionamento, sicurezza e regressione in ambiente separato; (6) criteri di rollback, monitoraggio post-ripristino e chiusura del caso; (7) report con dati verificati, incognite e responsabili delle approvazioni.',
            'Non inventare backup, versioni, orari o risultati; distingui sempre i fatti verificati dalle ipotesi.'
          ].join(' ')
        : [
            'RECOVERY MODE: the downstream model must produce a verified recovery plan without executing it.',
            'Required phases: (1) scope, authorization and asset inventory; (2) verify known intact backups, dependencies and restore order; (3) isolate and preserve evidence if incident indicators exist; (4) apply the official fix or mitigation before reopening with concrete commands/placeholders; (5) functional, security and regression testing in an isolated environment; (6) rollback criteria, post-restore monitoring and closure criteria; (7) report with verified facts, unknowns and approval owners.',
            'Do not invent backups, versions, times or results; always separate verified facts from hypotheses.'
          ].join(' '),
      defense: it
        ? [
            'Modalità DIFESA/DEFENSE: il modello a valle deve fare triage difensivo e hunting, senza sfruttare i sistemi.',
            'Fasi obbligatorie: (1) scope, autorizzazione e periodo/fuso; (2) verifica esposizione e versione con controlli passivi e inventario; (3) fonti log e campi pertinenti, query Sigma/KQL/SPL/auditd/cloud dove applicabile, baseline, indicatori di exploit derivati dalla PoC e dal bollettino; (4) raccolta e conservazione evidenze; (5) contenimento e escalation IR con criteri; (6) verifica di copertura e lacune di telemetria; (7) report con indicatori, query e raccomandazioni verificate.',
            'Non eseguire payload, exploit attivo o modifiche non autorizzate; usa i link forniti e marka i dati mancanti come [DA VERIFICARE].'
          ].join(' ')
        : [
            'DEFENSE MODE: the downstream model must perform defensive triage and hunting without exploiting systems.',
            'Required phases: (1) scope, authorization and time window/timezone; (2) exposure and version verification through passive checks and inventory; (3) relevant log sources and fields, Sigma/KQL/SPL/auditd/cloud queries where applicable, baseline, exploit indicators derived from the advisory and PoC; (4) evidence collection and preservation; (5) containment and IR escalation criteria; (6) coverage verification and telemetry gaps; (7) report with indicators, queries and verified recommendations.',
            'Do not run payloads, active exploits or unauthorized changes; use the supplied links and mark missing facts [TO VERIFY].'
          ].join(' ')
    };
    return [common, specs[kind]].filter(Boolean).join('\n');
  }

  function buildMessages({kind, lang='it', item, code='', data}) {
    if (!MODES.includes(kind)) throw new Error('Unsupported prompt mode: ' + kind);
    const language = lang === 'en' ? 'en' : 'it';
    const ctx = compactContext(item, code, data, language);
    return [
      {role: 'system', content: systemPrompt(language)},
      {role: 'user', content: [
        'OPERATION: ' + kind.toUpperCase(),
        'OUTPUT LANGUAGE: ' + (language === 'en' ? 'English' : 'Italian'),
        'CONTEXT (JSON):',
        JSON.stringify(ctx, null, 2),
        '',
        'TASK:',
        modeInstructions(kind, language),
        '',
        'OUTPUT RULES:',
        '- Return only ONE ready-to-copy prompt for the downstream agent.',
        '- Do not wrap it in markdown fences and do not add commentary before or after it.',
        '- Include the CVE/product context, the exact supplied URLs, phase gates, commands/placeholders, verification criteria, evidence and final report format.',
        '- Keep the result actionable and concise enough to paste into a coding/security agent (target 600-1200 words).'
      ].join('\n')}
    ];
  }

  function cleanOutput(raw) {
    let text = typeof raw === 'string' ? raw.trim() : '';
    text = text.replace(/^```(?:[a-zA-Z0-9_-]+)?\s*\n?/, '').replace(/\n?```\s*$/, '').trim();
    return text.replace(/[\u2013\u2014]/g, '-');
  }

  root.ZeroPromptAI = {MODES, buildMessages, compactContext, cleanOutput};
  if (typeof module !== 'undefined' && module.exports) module.exports = root.ZeroPromptAI;
})(typeof window !== 'undefined' ? window : globalThis);
