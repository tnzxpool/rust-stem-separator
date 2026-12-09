# Stato verificato - 9 dicembre 2026

## BS-RoFormer nel modulo 0.6.1

Il lettore Rust accetta anche checkpoint PyTorch `.ckpt`/`.pth` locali, valida
nomi e forme dei tensori e carica F16 come F32 senza Python o conversioni su
disco. Un checkpoint basso privato è passato 699/699 tensori e ha prodotto
due MP3 su 11 s: 201 s CPU, 318 MiB working set, RMS basso 0,0567.
Sul medesimo ingresso e tratto attivo di 2 s, il basso Rust e il riferimento
PyTorch hanno correlazione 0,99999997 e RMS quasi identico. Il vecchio test
PyTorch su 11 s richiese 36,6 s di inferenza e 786 MiB di working set:
il percorso Rust attuale riduce memoria ma e' molto piu' lento su CPU.
I due tempi usano ingressi diversi e non costituiscono un benchmark controllato.
All'ascolto, il basso specialistico manca all'inizio (rimane in `other`),
emerge nel tratto centrale e presenta artefatti nel finale: non è ancora
approvato come traccia definitiva. Il laboratorio Rust SCNet ha
prodotto 4 MP3 su 11 s in 11,87 s e 351 MiB, con basso numericamente identico
al riferimento Python; l'utente ha però sentito il basso assente e confinato
in `other`. SCNet da sola non è un profilo CPU5 valido. Nessun checkpoint o
audio privato è distribuito.

Una seconda prova privata ha usato finestre da 4 s e sovrapposizione 2: l'utente
ha giudicato migliorati sia l'inizio sia il finale. Nel primo intervallo di
2 s, il RMS del basso è passato da 0,000288 a 0,057593; `other-after-bass`
è sceso da 0,092098 a 0,067405. Il costo è salito a 358,31 s per 11 s audio,
con picco working set 376,6 MiB e RAM libera minima 2,52 GiB. La prova non
qualifica un brano intero né la modalità CPU5; il profilo e l'audio usati
restano privati e non sono nel repository.

## BS-RoFormer nel modulo 0.6.0

Feature specialist-bs e CLI stem-specialist compilate in release su CPU.
Test pubblicabili: codec MP3 sintetico e rifiuto stem ID con traversal, 2/2
passati. Prova privata MP3 in/out sul binario del modulo: due MP3 320 kb/s e
receipt.json, hash verificati, zero WAV/.part, 38,9 s per 2 s audio, picco
working set campionato 257 MiB. Il campione chitarra precedente di 11 s e'
stato giudicato utilizzabile dall'utente. Il sorgente allowlist conta 67 file
per circa 0,9 MB, senza pesi/audio privati. CPU5, GPU53, worker e integrazione
VoiceFollowing non sono ancora pronti.

## Contratto di modulo 0.5.0

Esportati dalla libreria `profiles::capabilities_json()` e dalla CLI leggera
`stem-module profiles` tre profili con stato esplicito: `cpu-five` e
`gpu-mega53` sono **planned-not-runnable**; `legacy-six-diagnostic` rimane
eseguibile solo come prova e ha qualità d'ascolto fallita. Nessun motore
SCNet/Mega53, peso, download automatico o adapter VoiceFollowing è stato
aggiunto. `MODULE_CONTRACT.md` definisce la futura interfaccia audio-in,
stem/receipt-out riusabile da più host, con disclaimer d'uso presentato
dal rispettivo host. La lista Mega53 contiene 53 ruoli unici, controllati
staticamente. La feature `legacy-demucs` isola la vecchia CLI e le sue
dipendenze native: la build predefinita non richiede ONNX Runtime. Toolchain
Rust minima 1.100.1 e Clippy installati sotto `.runtime/rustup-home` su H,
fuori dal pacchetto sorgente. `cargo test --locked --offline --all-targets`
PASS (nessun test nuovo), `cargo clippy --locked --offline --all-targets --
-D warnings` PASS, `cargo run --locked --offline --bin stem-module -- profiles`
PASS. `verify-public-source.ps1` PASS: 32 file sorgente ammessi, zero audio,
modelli o binari. La feature legacy non è stata ricompilata in 0.5.0; i
motori CPU5/GPU53 restano inesistenti. Le prove audio precedenti valgono
per 0.4.1 e non dimostrano la nuova interfaccia.

## Ascolto reale fallito e fix sicurezza non ancora compilato

L'utente ha ascoltato l'estratto 108–119 s: basso completamente assente e
altre tracce mescolate/distorte, quindi risultato non utilizzabile. Il mix
ricodificato suona corretto. Confronto con precedente WAV dello stesso identico
grafo/input: sei stem allineati a lag 0, correlazioni da 0,998 a 1,000; basso
circa -69 dBFS in entrambi. Il difetto principale precede la codifica MP3.
Anche un diverso campione centrale con 36 s di contesto e' stato giudicato
inutilizzabile dall'utente; non dichiarare HTDemucs-6s qualificato. Il codice
ora rifiuta `..` in suffissi di path non esistenti, ma questa piccola modifica
non e' stata ricompilata per la pausa CPU richiesta dall'utente. La vecchia
cartella source-only 0.4.1 e' quindi superata e non va pubblicata come
candidata corrente. Nessuna nuova inferenza o build dopo il feedback.

## Avvisi distribuzione, 0.4.1

Aggiornati gli avvisi sulle build GPLv3 di FFmpeg/FFprobe usate nei test e
sull'eseguibile PyInstaller di yt-dlp nella pipeline esterna. Il pacchetto
sorgente resta distinto dai binari e dai pesi; nessun cambio al DSP della
versione 0.4.0.

## Ingressi locali compressi, 0.4.0

Il decoder seleziona esplicitamente la prima traccia audio e accetta anche
M4A, WebM, Opus e MP4 locali, oltre a MP3/WAV/FLAC. Non include ricerca o
download YouTube. Prove sintetiche da un secondo: M4A/AAC e WebM/Opus hanno
prodotto ciascuno sette MP3, zero WAV e zero `.part`, rispettivamente in
8,43 s e 10,37 s parete. Restano non provati brano intero, cancellazione
durante inferenza e budget dell'app completa.

## Pulizia temporanei dopo annullamento, 0.3.1

Il comando `cleanup-stage <root> <output>` puo' rimuovere soltanto i file
`*.mp3.part` in stage marcati per quell'output, dopo arresto dei processi
figli. Prima scrive un manifest sotto la root H del progetto e conserva MP3
completi e log. Prova isolata con input volutamente non valido: lo stage
e' stato creato, un `.part` sintetico rimosso, un MP3 completato sintetico
conservato e manifest scritto. Il comando e' idempotente in assenza di `.part`.
Non e' ancora collegato al server VF e non dimostra l'annullamento end-to-end.

## Preparazione sorgente open source 0.3.0

Il modulo autonomo non richiede Python. `MODEL_CATALOG.json` e
`MODEL_ACQUISITION.md` documentano fonti, diritti e compatibilita'; la CLI
`models`, `model-acquire` e `model-check` mostra i termini, chiede una conferma
testuale e verifica sidecar e SHA-256 di file ottenuti separatamente. La
conferma non dimostra la lettura e non concede diritti. Nessun peso viene
scaricato automaticamente. HTDemucs-6s ha diritti commerciali irrisolti;
l'autore originale dice di non poterne concedere la licenza e chiede di non
essere contattato per questo. Altri pesi sono possibili solo dopo verifica
separata di licenza, architettura e prove audio; non sono supportati oggi.

`tools/verify-public-source.ps1` controlla per allowlist la cartella da
pubblicare; `tools/stage-public-source.ps1` ne prepara una copia pulita su H.
Questa e' una preparazione del sorgente, non una pubblicazione o una prova
dell'app VoiceFollowing. La distribuzione dell'app contiene ancora Python:
eliminarlo resta una direttiva distinta di integrazione e packaging.

Verifiche della 0.3.0: `cargo test --locked --offline --all-targets` passa
(2 test), `cargo clippy --locked --offline --all-targets -- -D warnings`
passa. `models`, `model-acquire` e `model-check` provati: nessun download,
hash ONNX e sidecar uguali agli artefatti delle prove CPU brevi. Il controllo
allowlist e lo staging sorgente passano con 29 file; la copia ha 29/29 hash
SHA-256 identici alla cartella sorgente e passa i test Cargo offline.
Nessun nuovo test audio o test dell'eseguibile VoiceFollowing in questa fase.

## Cartella sorgente GitHub

**Candidata per revisione e pubblicazione dei soli sorgenti.** La cartella
conteneva 23 file prima di questo documento, 134.616 byte, zero audio, modelli,
binari o reparse point. Il codice proprio e il motore Demucs ONNX vendorizzato
sono MIT, con avviso e licenza originali. Modello, FFmpeg e ONNX Runtime restano
esterni. Nessun push o release e' stato eseguito.

## Prove CPU

| Controllo | Esito |
| --- | --- |
| `cargo test --locked --offline --all-targets` | Passa; 1 test di contenimento dei percorsi |
| `cargo clippy --locked --offline --all-targets -- -D warnings` | Passa |
| MP3 sintetico, 8 s | 7 MP3, zero WAV e `.part`, 352.800 frame |
| Estratto musicale reale preesistente, 11 s | 7 MP3, 44,1 kHz stereo 320 kbit/s, tag ID3, 485.100 frame, durata 11 s, zero WAV e `.part` |
| Originale del test reale | SHA-256 invariato |
| Tempo e memoria test reale | 17,18 s parete; picco campionato processo + FFmpeg 928,7 MiB; RAM sistema disponibile minima 4.000,4 MiB |
| Riuso della stessa directory di output | Rifiutato senza cambiare file esistenti; ripresa non implementata |

Non e' una prova di qualita' all'ascolto, brano intero, uso totale sotto 8 GB
con VoiceFollowing, CUDA, o comportamento dopo annullamento forzato.

## Decisione di integrazione

**Non ancora integrabile nella VoiceFollowing distribuita.** Mancano handoff
`stembatch-vf-handoff-v1`, ripresa/idempotenza, pulizia dei soli temporanei
del job dopo kill, prova di coda/annullamento nell'app e misura CPU + server +
player sul brano intero sotto 8 GB. Il server e l'orchestrazione Python restano:
questa crate da sola non elimina i 4.700 file del runtime Python nella ZIP
candidata.

## Licenze dei pesi

La scheda Hugging Face del modello e il README del motore dichiarano termini
in conflitto per i checkpoint. Lo sviluppatore originale Demucs ha dichiarato
che i pesi non ricadono sotto la MIT del codice e sono forniti per scopi
scientifici; vedere `THIRD_PARTY.md`. Non includere pesi e
non attivare un download obbligatorio per un prodotto commerciale prima del
chiarimento. La cartella sorgente resta separata dai pesi.

## 2026-12-08 - prova P40 fuori dal modulo
Test privato sul Dell con il checkpoint bass specialistico locale, tramite runner diagnostico PyTorch; non e una funzionalita dello snapshot Rust 0.5.0. Su 2 s utili: 0,405 s inferenza P40, circa 496 MiB VRAM PyTorch riservati, parita CPU entro tolleranza PCM16; servizio HTNZ ripristinato. Il modulo Rust mantiene CPU5/GPU53 come planned-not-runnable. Vedere experiments/rust-model-transition/P40_PROBE_RESULT_2026-12-08.md. Nessun peso o audio incluso nella source-only.

## 2026-12-08 - Python nel runtime
La crate 0.5.0 non include il nuovo motore CPU5/GPU53. Il test P40 con PyTorch e solo diagnostico; non e una dipendenza prevista per la distribuzione. Gli utenti finali non dovranno installare Python se il porting di inferenza, DSP e MP3 sara completato e verificato. Il profilo CPU mira a dipendenze Rust pure; il profilo CUDA richiede comunque driver/librerie NVIDIA native. README e MODULE_CONTRACT precisano la distinzione.

## 2026-12-08 - correzione Python opzionale
Correzione requisito: il modulo Rust resta senza Python per profili implementati; la distribuzione VoiceFollowing deve avere base leggera senza Python incluso e scaricarlo/installarlo solo a richiesta per funzioni residue. Questo flusso e ancora da implementare e misurare; 0.5.0 CPU5/GPU53 sono planned-not-runnable.


## 2026-12-08 - uso normale senza Python
Chiarimento: base VoiceFollowing deve operare senza Python su avvio, archivio, scalette, riproduzione e mixer; nessun download durante l ascolto. Modulo Rust autonomo per i profili implementati, Python opzionale soltanto per funzioni avanzate del prodotto. Stato attuale non qualificato per questo gate.


## 2026-12-08 - import MP3 base
Import MP3 e separazione base sono requisito base senza Python; CPU5 non ancora eseguibile ne qualificato all ascolto. Mega53 e altri specialisti restano opzioni avanzate.


## 2026-12-08 - adattatore Candle RoFormer
Esperimento esterno candle-roformer-adapter: fonte MIT fissata, esempio MP3 Rust compila, schema chitarra 675/675 ma inferenza dev non ha finito entro i timeout; release build in corso. Non e integrato nel modulo 0.5.0, CPU5/GPU53 restano non eseguibili. Report experiments/rust-model-transition/CANDLE_ADAPTER_2026-12-08.md.


## 2026-12-08 - release fermata per RAM
Adattatore sperimentale non integrato: schema chitarra Rust 675/675, MP3 example dev compilato ma inferenza dev timeout; release non completata per guard RAM. Quindi CPU5 ancora planned-not-runnable, nessun MP3 Rust nuovo da ascoltare.


## 2026-12-09 - adattatore chitarra Rust

Laboratorio Candle RoFormer: build release e inferenza CPU riuscite con checkpoint chitarra locale, due MP3 diretti da 11,05 s e 320 kb/s, zero WAV. 189,1 s parete per 11 s audio con due thread; ascolto ancora da valutare. Non e' integrato nel CLI pubblico; CPU5 e GPU53 restano non eseguibili. Nessun peso o campione privato da pubblicare.

## 2026-12-09 - MP3 in/out senza Python

Il binario release ha letto un MP3 privato gia' prodotto, separato 2 s su CPU e scritto due nuovi MP3 diretti senza WAV ne' Python: 31,8 s parete, 276 MiB working set campionato, RAM libera minima 1,97 GiB. E' una verifica tecnica di codec/inferenza, non un giudizio di qualita' ne' il percorso CPU5 completo.

## 2026-12-09 - CLI specialista esterna

Nel laboratorio Candle RoFormer, il binario release stem-specialist accetta input MP3, checkpoint, profilo, directory nuova e stem ID. Test CPU 2 s riuscito: 32,4 s parete, picco working set 275 MiB, RAM libera minima 1,74 GiB; output due MP3 diretti e receipt.json, zero WAV e zero .part. Hash SHA-256 di input, modello, profilo e output verificati; ID con traversal respinto senza creare directory. E' un'interfaccia sperimentale, non ancora nel modulo distribuibile; qualita' d'ascolto e CPU5 ancora aperti.
