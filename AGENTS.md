# 0dayNews — guida di stile del lettore

**Riferimento approvato dal proprietario — Sites, versione 52.** Questa guida descrive l’aspetto da conservare. Attendi il via esplicito del proprietario prima di modificare l’interfaccia. Il ramo locale e le versioni salvate successivamente possono differire dalla 52.

Per un intervento autorizzato, confronta prima la vista interessata con queste regole. Lavora sul ramo di design e verifica in anteprima privata. Tieni separati grafica, comportamento e dati. Una richiesta grafica non autorizza merge, pubblicazioni o cambi a raccolta dati, segreti e integrazioni.

## Griglia e densità

- Testata fissa durante lo scorrimento. Marchio a sinistra, ricerca allineata al feed, aggiornamento, lingua e tema a destra. Sotto la ricerca riserva 36 px ai filtri attivi per mantenere stabile il feed.
- Da 1221 px, filtri a sinistra, lettura al centro e timeline a destra. Contenitore centrato fino a 1590 px. Riga di lettura fino a 704 px, con colonna dell’ora larga `clamp(52px, 4.12vw, 60px)` e testo nello spazio restante.
- Fino a 1220 px, la timeline lascia posto al calendario. Fino a 920 px, ricerca su seconda riga e filtri in un pannello. Fino a 650 px, riserva 48 px all’ora, sposta la categoria in alto a destra e usa l’intera larghezza per metadati e dettagli.
- Separa le notizie con un filetto da 1 px. Lascia 4 px sopra la barra, 3 px fra titolo e sintesi, 4 px prima dei metadati e 10 px in fondo, ridotti a 9 px su mobile. Riduci i vuoti prima di comprimere testo e aree cliccabili.

## Anatomia della notizia

1. **Fascia superiore.** Riporta la data a sinistra una volta per gruppo, al cambio di giorno o nel passaggio dai bollettini al feed ordinario. Azioni a destra anche sulle righe senza data. Evita intestazioni vuote.
2. **Lettura.** Titolo e sintesi hanno priorità. Allinea l’ora in basso a sinistra rispetto al titolo. Sotto l’ora, all’inizio della sintesi, centra la freccia da 13 px in un’area trasparente da 44 × 44 px. Tieni data e ora su righe distinte. Mostra la sintesi per intero. Il dettaglio aggiunge contesto senza ripeterla.
3. **Bollettino ufficiale.** Usa la griglia ordinaria anche per l’Advisory in evidenza. Un’unica barretta arancione da 2 px sulla sinistra collega al bollettino. La dicitura “Advisory” compare centrata al passaggio o al focus, verticale su desktop e orizzontale fino a 920 px. Evita banner aggiuntivi.
4. **Metadati.** Allinea CVE, discussione e fonte. Mantieni fermi fonte e comandi durante l’espansione su desktop. Mostra la CVE di severità maggiore secondo i dati disponibili, poi `+N`. Espandi le altre in linea, a capo se necessario, senza popup, scorrimento laterale o spostamenti dei comandi. Su mobile la fonte può passare sotto. Conserva i riferimenti NIST/NVD. Non dedurre punteggi, esposizione o compromissione.

## Una sola barra di azioni

Usa lo stesso gruppo in tutte e tre le viste, per notizie ordinarie e bollettini, a dettaglio chiuso o aperto. Allinea verticalmente i centri delle icone. Mantieni questo ordine da sinistra a destra, omettendo le voci non pertinenti senza lasciare buchi.

| Posizione | Elemento | Aspetto e stato |
| --- | --- | --- |
| 1–2 | Red Prompt e Reproduce & Fix | Spada rossa e scudo con spada viola. Due segnaposto grafici inattivi, affiancati quando è presente una CVE o una PoC segnalata. |
| 3 | La vicenda | Solo per notizie correlate. |
| 4–5 | Correzione e Difesa | Chiave inglese per le CVE, con accento ambra al passaggio o al focus. Scudo blu per CVE o PoC segnalata, pieno solo a pannello aperto. |
| 6–7 | Salva e Condividi | Cuore rosso pieno se salvato. L’icona di condivisione copia il link alla notizia. |
| 8 | Stato di lettura | Spunta per “Segna letta”, busta per “Segna da leggere”. Aggiorna anche il nome accessibile. |
| 9 | Fonte | Distingui articolo originale verificato, riferimento ufficiale e homepage della testata. In assenza di destinazione verificata lascia la voce inattiva. |

- **Segnaposto.** Usa due immagini semantiche con nome e dicitura “Solo anteprima”, ciascuna in 30 × 44 px, distanti 2 px. Escludile dalla tabulazione. Nessun link, gestore, chiamata o apertura del dettaglio al tocco.
- **Desktop.** Icone SVG da 16 px con tratto 1,45. Comandi da almeno 44 × 44 px, distanti 4 px. Con puntatore preciso e barra larga almeno 28 rem, mostra le sole icone. Al passaggio o al focus, colloca l’etichetta nello spazio libero a sinistra o sopra la barra, senza coprire comandi o spostare il contenuto.
- **Touch e spazi stretti.** Affianca testo e icona. Se la barra va a capo, allinea le righe a destra, conserva l’ordine e tieni uniti i due segnaposto.
- **Accessibilità.** Mantieni fermi i comandi e usa transizioni brevi per il colore. Evita rotazioni delle icone di azione. Usa nomi accessibili, `aria-pressed` per selezioni e salvataggi, `aria-expanded` e `aria-controls` per le aperture. Focus visibile da 2 px. Rispetta `prefers-reduced-motion`.

## Tipografia e temi

Inter 400 con interlinea 1,5. Titoli di peso 540, interlinea 1,35 e dimensione `clamp(1.125rem, 1.34vw, 1.25rem)`. Sintesi da 1 rem. Fino a 650 px usa rispettivamente 1,1 e 0,95 rem. Data da 0,9 rem, peso 550. Ora da 0,875 rem con cifre tabulari. IBM Plex Mono per le CVE.

| Ruolo | Scuro | Chiaro |
| --- | --- | --- |
| Fondo e titolo | `#101010` / `#f3f3f4` | `#fff1ed` / `#2b1d1b` |
| Corpo, metadati e divisori | `#d0d0d3` / `#a7a7ac` / `#282829` | `#483330` / `#6a514b` / `#e7c7bf` |
| Blu, arancione e ambra | `#9cd5ff` / `#ff916f` / `#e9b86a` | `#135b8a` / `#963512` / `#80501a` |
| Rosso e viola | `#ff6374` / `#d7a5ff` | `#a42644` / `#6f2e91` |

## Viste, filtri e cronologia approvati

- **Advisory in cima** è la scelta iniziale in assenza di preferenze. Raggruppa i bollettini ufficiali senza duplicati, poi ordina il resto dal più recente. **Cronologico** ordina tutto per data e ora senza fissare notizie. **Solo advisory** mostra i bollettini. Rispetta la scelta esplicita nel link, poi quella ricordata. Icone da 14 px, altezza minima 44 px, linea blu da 2 px sotto l’intero comando attivo.
- Separa Selezione e Preferiti dai filtri Lette, Non lette e Da non perdere. La categoria della notizia condivide filtro e stato con la barra laterale. **Azzera filtri** accanto a **Filtri** cancella ricerca e filtri conservando sezione e ordinamento. PoC ed Exploit restano disabilitati. Scartate mostra solo le notizie scartate.
- La timeline usa l’altezza disponibile fino al fondo della finestra. **Più giorni** segue l’ultima tacca, avvicina le tacche e le assottiglia nella stessa barra. Usa solo giorni documentati. Mantieni l’archivio in sola lettura e lo scorrimento del feed libero fuori dalla timeline.

## Verifica rapida dopo modifiche autorizzate

- A 1440 e 1280 px controlla le tre viste, una notizia ordinaria, un Advisory e più CVE. Prova mouse e tastiera, etichette, dettaglio, cambio filtro e un giorno di archivio reale.
- A 390 e 320 px prova il tocco, i ritorni a capo e la leggibilità di data e ora. Verifica entrambe le lingue e i due temi. Controlla che stati, testi e link corrispondano alle azioni e che i segnaposto restino inattivi.

## Proposte sospese — non implementare

- Cronologico predefinito, poi Advisory prima e Solo advisory. Icone leggermente più grandi e selezione limitata alla sola icona.
- Divisori giornalieri originali ispirati all’Osservatorio di Enkk.
- Filtri più granulari con fonti raggruppate e conteggi. “Includi scartate” con barra grigia e “Solo scartate”.

Le nuove regole di selezione e di classificazione Breaking non sono approvate. Conserva quelle esistenti.
