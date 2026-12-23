# 0DayNews

[0DayNews](https://sverz1.github.io/zerodaynews/) è un osservatorio indipendente di cybersecurity in italiano e inglese: feed pubblici, CVE, advisory, PoC pubbliche, KEV e aggiornamenti live. Il sito è statico, senza account, backend o dipendenze a runtime.

## Avvio locale

```bash
python3 scripts/serve.py 4173 0.0.0.0
```

- Italiano: http://localhost:4173/
- English: http://localhost:4173/?lang=en
- Proxy AI locale: `POST /api/prompt` (solo loopback; usa `OPENROUTER_API_KEY`, `~/.strix/keys/openrouter` o `~/.pi/agent/auth.json`)

## Funzioni

- **Feed e annunci**: tutti gli elementi validi dei feed vengono conservati, senza tetti globali o per fonte. Advisory, CISA, CERT-AGID, CISA News, KEV e titoli con CVE, patch o hotfix non vengono filtrati come rumore. Gli elementi a basso segnale restano disponibili con «Scartate». Se un feed fallisce o risponde poco, lo snapshot precedente viene preservato.
- **CVE e severità**: codice CVE monospaziato con gravità e punteggio; tacche della timeline colorate con la severity massima del giorno (critica lilla, alta corallo, media menta, bassa azzurra, neutra senza CVE).
- **PoC pubbliche**: ogni notizia con repository pubblici validi mostra un badge `PoC ×N` ben visibile nella riga e una sezione dedicata nel dettaglio con tutti i repository verificati e linkati direttamente. Filtro rapido `PoC` nella sidebar. Se un repository scompare, la copia locale archiviata resta disponibile e viene mostrata con la data di cattura; gli URL reali delle PoC vengono passati anche ai prompt operativi.
- **UID random e rate limit**: ogni snapshot PoC usa un UID casuale da 128 bit (`p/<32hex>.zip|md`) salvato come `archive_uid`; i vecchi percorsi R2 vengono rimossi per impedire l’enumerazione. `cloudflare-worker/` contiene il Worker proxy con rate limit per IP (30 richieste/minuto) e download forzato; il backup locale usa l’API S3 autenticata e non consuma il rate limit pubblico.
- **R2 storage indipendente**: quando `R2_ACCOUNT_ID`, `R2_BUCKET`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` e `R2_PUBLIC_BASE_URL` sono configurati, `scripts/archive_pocs.py` carica ogni snapshot su Cloudflare R2 e salva `archive_url` in `archive/pocs/index.json` e `data.js`. La tabella PoC usa il download R2 con `Content-Disposition: attachment`, mantenendo la copia locale come fallback. Il proxy pubblico è `https://0daynews-pocs.sverz1-0daynews.workers.dev` con rate limit per IP; `scripts/r2_storage.py` è il client S3 SigV4 senza dipendenze; `scripts/backup_r2.py --dest <cartella>` scarica e verifica un backup locale.
- **Archivio PoC e Markdown**:
- **Archivio PoC e Markdown**: ogni PoC pubblica viene scaricata in `archive/pocs/` (snapshot ZIP, oppure README/metadati per repository oltre 512 KB); se il repository originale viene rimosso, il lettore usa la copia locale e mostra data di cattura. Le notizie sono indicizzate in `archive/news/index.md` con file giornalieri e sezione PoC.
- **Categoria Mobile e fonti**: categoria `Mobile` dedicata e feed Help Net Security Mobile, BleepingComputer Mobile e ProjectDiscovery Nuclei aggiunti alle fonti red.
- **Fonti offensive e ricerca**: alle fonti esistenti si aggiungono Exploit-DB, Full Disclosure, oss-sec, watchTowr Labs, ProjectDiscovery, OffSec, Hack The Box e Metasploit, con gli stessi filtri, monogrammi, raggruppamento e controllo link del resto delle fonti.
- **Link verificati**: controllo HTTP di articoli, riferimenti, fix, advisory e PoC; niente link `#` o 404 pubblicati. Fallback HEAD/GET e retry per evitare falsi negativi.
- **Selezione editoriale ibrida**: `config/editorial_policy.json` e `config/sources.json` definiscono autorità delle fonti, pesi, soglie, HOT e Breaking basato su evidenze recenti (KEV, sfruttamento attivo, gravità critica, PoC, patch/advisory) con scadenza.
- **Classificazione zero-shot via OpenRouter**. Il flusso ordinario usa `deepseek/deepseek-v4.1-flash-1214` in modalità JSON con ragionamento esteso disattivato. La riserva è `openai/gpt-4.1-nano`. Il modello fornisce segnali redazionali aggiuntivi. Le regole deterministiche decidono la selezione finale anche in assenza del servizio. Il campo `editorial.model` di `data.js` identifica chi ha prodotto il segnale.
- **Cache editoriale**. Per gli stessi contenuti e la stessa versione del prompt, `editorial/cache.json` conserva le valutazioni Gemini con modello, chiave e data originali. Hanno priorità le notizie nuove o cambiate, poi le valutazioni scadute (45 giorni). In caso di rinvio o errore rimane la valutazione precedente dello stesso contenuto. Massimo 300 notizie per ciclo nei limiti del budget configurato in `config/editorial_policy.json`.
- **Storie ed evidenze automatiche**: le vicende sono raggruppate a build time per CVE condivisi e oggetto semantico (`editorial.story_subject`), senza liste regex; ogni notizia espone `editorial.evidence` con stato, fonte e riferimenti verificabili e `editorial.decision`.
- **Audit fonti e valutazione modello**: `scripts/source_audit.py` genera `config/sources_audit.json` e `archive/source-audit.md`; `scripts/evaluate_editorial.py` misura accuratezza e macro-F1 sul gold set `editorial/gold.json` e scrive `archive/editorial-eval.md`. Il budget LLM è tracciato in `editorial/usage.json`.
- **Ottimizzazioni costo prompt**: contesto ridotto e messo in testa per riusare il prefix caching tra IT/EN; budget giornaliero dinamico legato anche al mese; prenotazione del costo massimo per le chiamate in corso; stop immediato su 400/401/402/403; niente split dei batch su errori di budget/autorizzazione; scritture atomiche; `PROMPT_DRY_RUN=1` per stimare senza chiamare il modello. Il refine resta obbligatorio per non perdere qualità.
- **Budget prompt**: la generazione dei prompt ha un tetto di default di **1,00 USD/giorno** e **4,00 USD/mese**, tracciato in `prompts/usage.json`; superato il limite si ferma e lascia i prompt esistenti invariati.
- **Prompts operativi precompilati e verticali**:
- **Prompt operativi precompilati e verticali**: `Correzione/Fix`, `Difesa`, `Red Prompt` e `Reproduce & Fix` (purple) vengono creati una sola volta e salvati staticamente in `prompts/`. Il generatore raccoglie le fonti grezze di ogni vulnerabilità: record CVE completo, advisory e patch, diff della patch quando disponibile, codice e file delle PoC archiviate, URL e riferimenti. Un primo modello produce un dossier tecnico dopo aver letto queste fonti; un secondo modello scrive i prompt verticali e un terzo passaggio li affina in modo adversariale. Red e purple includono tradecraft offensivo furtivo/evasivo; fix applica patch o mitigazione e verifica la chiusura senza exploit tramite CLI locale, versioni, configurazione e health check; defense e identify breach leggono i log e cercano indicatori di compromissione. Le skill verticali offensive sono in `scripts/offensive_skills.json`, i dossier in `prompts/analysis/`. Il workflow GitHub `Generate OpenRouter prompts` usa il secret `OPENROUTERAPI` per generare i prompt mancanti delle nuove notizie.
- **Timeline laterale**: trascina o clicca in qualsiasi punto della colonna destra per aprire il giorno più vicino, con CVE cliccabili, animazione di salita e preview stabile senza dover colpire la linea.
- **Lettura**: ricerca `/`, filtri per categorie, fonti, genere, periodo, salvataggi, preferiti, scartate, tema chiaro/scuro, lingua IT/EN, note dell'osservatore, «La vicenda», Breaking e Macchina Zero in stile pixel retrò.
- **Aggiornamento**: workflow GitHub Actions e cron esterno aggiornano `data.js`; la pagina controlla gli aggiornamenti ogni minuto.

## Build e test

Python 3.11 o successivo, sola libreria standard per il generatore.

```bash
python3 -B scripts/build_data.py
python3 -B scripts/build_data.py --check-links
python3 -B -m unittest discover -s scripts -p 'test_*.py'
node scripts/test_editorial.cjs
```

Il workflow `.github/workflows/update-data.yml` aggiorna solo 0DayNews e pubblica `data.js` quando cambia.

## Crediti

La firma “cloned from enkk with” rimanda a [Osservatorio AI di Enkk](https://enkk.me/aio/). Progetto indipendente, non affiliato a Enkk. Icona di Macchina Zero da [antirez/macchinazero](https://github.com/antirez/macchinazero), licenza MIT. Inter e IBM Plex Mono sono locali, con [licenza OFL](assets/fonts/OFL.txt). Titoli, favicon e marchi restano dei rispettivi titolari.
