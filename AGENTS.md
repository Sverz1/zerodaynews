# 0dayNews — guida di stile del lettore

**Riferimento approvato dal proprietario — lettore A con divisori verdi.** La versione 52 di Sites resta il riferimento per gli elementi grafici invariati. Attendi il via esplicito del proprietario prima di modificare l’interfaccia. Il ramo locale e le versioni salvate successivamente possono differire dal riferimento.

Per un intervento autorizzato, confronta prima la vista interessata con queste regole. Lavora sul ramo di design e verifica in anteprima privata. Tieni separati grafica, comportamento e dati. Una richiesta grafica non autorizza merge, pubblicazioni o cambi a raccolta dati, segreti e integrazioni.

## Griglia e densità

- Testata fissa durante lo scorrimento. Marchio a sinistra, ricerca allineata al feed, lingua e tema a destra. Centra sotto la ricerca “Updated at …” o “Aggiornato alle …” con una piccola icona di aggiornamento. Usa l’ora locale della generazione effettiva dei dati. Il clic su testo o icona ricarica il feed senza aprire pannelli e mantiene filtri, preferiti, stato di lettura e impostazioni. Riserva sempre la riga dei filtri attivi sotto la ricerca, 36 px con mouse e 44 px su touch. Alla selezione e deselezione di una categoria anima soltanto il contenuto, mantieni fermi testata e comandi e conserva lo scorrimento dove i risultati lo consentono.
- Da 1221 px, filtri a sinistra, lettura al centro e timeline a destra. Contenitore centrato fino a 1590 px. Riga di lettura fino a 704 px, con colonna dell’ora larga `clamp(52px, 4.12vw, 60px)` e testo nello spazio restante.
- Fino a 1220 px, il comando CVE in testata dà accesso alla cronologia. Fino a 920 px, ricerca su seconda riga e filtri in un pannello. Fino a 650 px, riserva 48 px all’ora, sposta la categoria in alto a destra e lascia spazio al preferito a destra anche quando i metadati passano su più righe.
- Separa le notizie con un filetto da 1 px. Lascia 4 px sopra la barra, 3 px fra titolo e sintesi, 4 px prima dei metadati e 10 px in fondo, ridotti a 9 px su mobile. Riduci i vuoti prima di comprimere testo e aree cliccabili.

- **Stabilità.** Mantieni fermi testata, larghezza delle colonne, scorrimento laterale e punto di clic per ogni filtro, vista, ordine, azzeramento e aggiornamento. Conserva le pagine caricate e lo scorrimento del documento entro il limite dei nuovi risultati. Con pochi elementi mostra le righe disponibili o il messaggio vuoto, senza riempitivi. Riserva spazio a spunte, conteggi e comandi di azzeramento. Verifica prima, durante e dopo la transizione anche a metà pagina e a fondo pagina.

## Anatomia della notizia

1. **Giorno e azioni.** Centra la data estesa in verde fra due linee sottili simmetriche sfumate verso i bordi. Mostrala all’inizio e a ogni cambio di giorno, anche tra bollettini e notizie. Evita doppioni a parità di data, anche al cambio di pagina. Mantieni le azioni allineate a destra senza intestazioni vuote.
2. **Lettura.** Ripeti a sinistra la data breve e sotto l’ora reale della notizia, sempre leggibili anche al passaggio. Allineale al titolo, in alto su mobile. Sotto l’ora, all’inizio della sintesi, centra la freccia da 13 px in un’area trasparente da 44 × 44 px. Su mobile riserva l’intera area anche senza sintesi per evitare sovrapposizioni con MZ. Mostra la sintesi per intero. Il dettaglio aggiunge contesto senza ripeterla.
3. **Bollettino ufficiale.** Usa la griglia ordinaria anche per l’Advisory in evidenza. Un’unica barretta arancione da 2 px sulla sinistra collega al bollettino. La dicitura “Advisory” compare centrata al passaggio o al focus, verticale su desktop e orizzontale fino a 920 px. Evita banner aggiuntivi.
4. **Metadati.** Allinea CVE, discussione e fonte. Mantieni fermi fonte e comandi durante l’espansione su desktop. Mostra la CVE di severità maggiore secondo i dati disponibili, poi `+N`. Espandi le altre in linea, a capo se necessario, senza popup, scorrimento laterale o spostamenti dei comandi. Su mobile la fonte può passare sotto. Conserva i riferimenti NIST/NVD. Non dedurre punteggi, esposizione o compromissione.

5. **Titolo e vicenda.** Titolo selezionabile e credito portano alla stessa notizia editoriale quando la destinazione è attendibile. Altrimenti il titolo apre il dettaglio interno come la freccia. Integra le correlate nello stesso dettaglio, con data breve, titolo e fonte. Segna con puntina e “Principale” soltanto la capofila indicata dai dati. Sulle secondarie usa “Vai alla vicenda”. Escludi la riga corrente e ometti il gruppo per gli articoli isolati.
6. **Marchi.** Usa le icone originali locali delle testate in uno spazio di 22 px, 20 px su mobile e 24 px sui monitor grandi. Mantieni il nome accanto. Allinea solo il logo del produttore o della tecnologia a sinistra del titolo, anche su mobile. Il nome resta disponibile come testo alternativo e al passaggio. Usa soltanto il campo editoriale già assegnato alla scheda. Lascia il fulmine rosso e la sigla PoC accanto ai codici CVE. Spazio di 20 px per il marchio ufficiale. Ometti il segno senza aggiungere testo visibile se il dato è incerto o l’immagine manca.
7. **Badge nella notizia.** Colora di rosso il fulmine pieno da 16 px, la sigla PoC e il conteggio. Il clic apre o chiude una tabella con la dicitura “Esempi simulati” e tre sole colonne, CVE, Progetto e URL. Il conteggio determina il numero di righe. Usa soltanto identificativi fittizi CVE-DEMO, nomi inventati e indirizzi inerti su example.invalid, visibili per intero anche a capo su mobile. Nessuna destinazione esterna o corrispondenza con risorse reali. Nella barra laterale mantieni il testo neutro e colora solo il fulmine attivo.
8. **Aggiornamento.** Mostra subito i caratteri definitivi e il tema salvato. Lascia intatti i nodi del lettore se i dati sono invariati. Se cambia solo l’orario aggiorna le cifre a larghezza fissa.

## Una sola barra di azioni

Usa lo stesso gruppo in tutte e tre le viste, per notizie ordinarie e bollettini, a dettaglio chiuso o aperto. Allinea verticalmente i centri delle icone. Mantieni questo ordine da sinistra a destra, omettendo le voci non pertinenti senza lasciare buchi.

| Posizione | Elemento | Aspetto e stato |
| --- | --- | --- |
| 1–2 | Red Prompt e Reproduce & Fix | Spada rossa e scudo con spada viola. Mantieni sagoma e orientamento fissi in ogni stato, varia solo il colore. Due segnaposto grafici inattivi, affiancati quando è presente una CVE o una PoC segnalata. |
| 3–4 | Correzione e Difesa | Chiave inglese per le CVE, con accento ambra al passaggio o al focus. Scudo blu per CVE o PoC segnalata, pieno solo a pannello aperto. |
| 5 | Condividi | Icona neutra. Al passaggio il blu scende dall’alto, all’uscita torna neutra. Mantieni la copia del link, il focus visibile e il colore senza animazione con movimento ridotto. |
| 6 | Stato di lettura | Spunta verde per letta, busta gialla per da leggere. L’icona indica lo stato corrente. Testo e nome accessibile chiariscono l’azione inversa. |
| 7 | Fonte | Indica destinazione e dominio al passaggio e al focus. Distingui articolo originale, riferimento ufficiale, scheda NVD, link della testata e sua homepage. Senza link verificabile mostra l’indicazione inattiva con icona distinta. |

- **Preferito.** Un solo comando sul margine destro della notizia, separato dalla barra delle azioni. Su mouse appare al passaggio sulla riga o al focus. Su touch resta raggiungibile. Da salvato mostra sia il cuore rosso pieno sia la linea verticale rossa al suo fianco, visibili anche fuori hover e dopo la ricarica. Un secondo clic annulla il salvataggio senza spostare il testo.
- **Segnaposto.** Usa due immagini semantiche con nome e dicitura “Solo anteprima”, ciascuna in 30 × 44 px, distanti 2 px. Escludile dalla tabulazione. Nessun link, gestore, chiamata o apertura del dettaglio al tocco.
- **Desktop.** Icone SVG da 16 px con tratto 1,45. Comandi da almeno 44 × 44 px, distanti 4 px. Con puntatore preciso e barra larga almeno 28 rem, mostra le sole icone. Al passaggio o al focus, colloca l’etichetta nello spazio libero a sinistra o sopra la barra, senza coprire comandi o spostare il contenuto.
- **Touch e spazi stretti.** Affianca testo e icona. Se la barra va a capo, allinea le righe a destra, conserva l’ordine e tieni uniti i due segnaposto.
- **Accessibilità.** Mantieni fermi i comandi e usa transizioni brevi per il colore. Evita rotazioni delle icone di azione. Usa nomi accessibili, `aria-pressed` per selezioni e salvataggi, `aria-expanded` e `aria-controls` per le aperture. Focus visibile da 2 px. Rispetta `prefers-reduced-motion`.

## Tipografia e temi

Inter 400 con interlinea 1,5. Titoli di peso 540, interlinea 1,35 e dimensione `clamp(1.125rem, 1.34vw, 1.25rem)`. Sintesi da 1 rem. Fino a 650 px usa rispettivamente 1,1 e 0,95 rem. Divisore da 1,04 rem, peso 600. Data breve da 0,75 rem e ora da 0,875 rem con cifre tabulari. IBM Plex Mono per le CVE. Barra laterale in carattere di sistema, interlinea 1,5 e spaziatura normale. Filtri, Categorie, Periodo e Genere condividono titoli da 14 px di peso 600, opzioni da 14 px di peso 400, conteggi e comandi di azzeramento da 12 px di peso 400.

| Ruolo | Scuro | Chiaro |
| --- | --- | --- |
| Fondo e titolo | `#101010` / `#f3f3f4` | `#fff1ed` / `#2b1d1b` |
| Corpo, metadati e divisori | `#d0d0d3` / `#a7a7ac` / `#282829` | `#483330` / `#6a514b` / `#e7c7bf` |
| Blu, arancione e ambra | `#9cd5ff` / `#ff916f` / `#e9b86a` | `#135b8a` / `#963512` / `#80501a` |
| Rosso e viola | `#ff6374` / `#d7a5ff` | `#a42644` / `#6f2e91` |

## Viste, filtri e cronologia approvati

- **Lingua.** Prima apertura in inglese anche con browser italiano. Rispetta il parametro esplicito di lingua e il cambio manuale italiano/inglese.
- **Ordine.** In assenza di ordine esplicito, dal più recente senza pin anche con una vecchia preferenza Advisory. Mostra solo “Advisory in cima” e “Solo advisory”, inizialmente spenti e mutuamente esclusivi. Il primo raggruppa i bollettini ufficiali senza duplicati e ordina il resto per data, il secondo mostra solo i bollettini. Un secondo clic disattiva la scelta. Rispetta i link con ordine esplicito. Mantieni icone da 14 px e altezza minima di 44 px, testo neutro e stabile, accento celeste e tratto centrato da 10 × 2 px solo sotto l’icona attiva.
- **Barra laterale.** Tre icone affiancate senza cornici per Selezione, Preferiti e Da non perdere. Indica la vista attiva con colore, piccolo tratto e nome sotto le icone. Niente selettore A/B. Sotto, Lette e Non lette si escludono a vicenda e sono deselezionabili. La categoria della notizia condivide filtro e stato con la barra laterale. Azzera filtri cancella ricerca e filtri conservando vista e ordinamento. Scartate mostra solo le notizie scartate.
- **Filtri redazionali.** PoC indica una segnalazione pubblica già attestata. Quando è attivo colora di rosso solo il fulmine. Exploit indica esclusivamente sfruttamento documentato in attacchi reali. Usa i due stati editoriali espliciti, senza inferenze da testo o gravità. I filtri si combinano, si disattivano al secondo clic e si azzerano con gli altri. Mantieni `aria-pressed`, le spiegazioni bilingui, un messaggio specifico se mancano risultati e lo scorrimento. Mostra le notizie senza elenchi di codice o link a materiale operativo.
- **Categorie e fonti.** Usa lo stesso comando centrato per espandere e richiudere le voci. Glifo “…” da 18 px e area da 44 × 44 px, stessi colori e spaziature. Usa “Espandi tutto” e “Chiudi tutto” con suggerimento, nome accessibile che include il gruppo, `aria-expanded` e piccolo accento quando aperto. Mantieni sei categorie a elenco chiuso, tutte a elenco aperto, sempre nello stesso ordine. Riserva lo spazio della spunta. Per più categorie riassumi la selezione con il numero, conserva i nomi accessibili e tieni la X visibile nella riga sotto la ricerca. Per Altro usa triangolo, quadrato e cerchio anche nella notizia e nei filtri attivi. Mostra prima le fonti con almeno 15 notizie nell’edizione, escluse le scartate. I conteggi seguono i filtri. I puntini rivelano le fonti sotto soglia e la ricerca include tutte le fonti. Aggiungi le righe sotto i puntini di entrambi i gruppi, tenendoli raggiungibili durante lo scorrimento. Il caricamento di altre notizie resta indipendente.
- **Cronologia CVE.** Usa l’altezza disponibile fino al fondo della finestra. Più giorni segue l’ultima tacca. Il conteggio apre e richiude i singoli codici nella barra laterale. Su mobile usa l’elenco compatto. Ogni codice porta direttamente alla notizia pertinente. Se occorre recuperare una scheda storica, mostra solo quella nel feed senza pannello Archivio o elenco dell’intera giornata. Mantieni lo storico in sola lettura, le date documentate e lo scorrimento libero del feed. Non inventare ore, punteggi o link mancanti.

## Verifica rapida dopo modifiche autorizzate

- A 1440 e 1280 px controlla i tre ordinamenti, una notizia ordinaria, un Advisory e più CVE. Prova mouse e tastiera, etichette delle fonti, salvataggio dopo la ricarica, dettaglio, cambio filtro e un giorno di archivio reale.
- A 390 e 320 px prova il tocco, i ritorni a capo, il refresh, entrambi i comandi “…” e la leggibilità di data e ora. Verifica entrambe le lingue e i due temi. Controlla che stati, testi e link corrispondano alle azioni e che i segnaposto della prova privata restino inattivi.

## Proposte sospese — non implementare

- Filtri più granulari con fonti raggruppate e conteggi. “Includi scartate” con barra grigia e “Solo scartate”.

Le nuove regole di selezione e di classificazione Breaking non sono approvate. Conserva quelle esistenti.
