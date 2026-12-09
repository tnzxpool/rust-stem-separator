# Rust Stem Separator

## Specialista BS-RoFormer sperimentale

La feature `specialist-bs` include un motore Rust CPU per checkpoint locali
BS-RoFormer compatibili, in formato safetensors oppure PyTorch `.ckpt`/`.pth`.
Il comando `stem-specialist` riceve audio locale,
checkpoint, profilo YAML, una nuova directory di uscita e uno stem ID. Produce
due MP3 diretti a 320 kb/s e `receipt.json` con gli hash SHA-256; `--wav` e'
una scelta esplicita. Accetta anche MP3 in ingresso senza Python. Il checkpoint
chitarra locale ha prodotto un estratto giudicato utilizzabile all'ascolto,
ma il profilo CPU a cinque tracce e l'integrazione VF restano da completare.

```powershell
cargo build --locked --offline --release --features specialist-bs --bin stem-specialist
stem-specialist <input.mp3> <model.safetensors|model.ckpt> <profile.yaml> <new-output-dir> guitar
cargo test --locked --offline --release --features specialist-bs --test mp3_codec --test specialist_cli
```

Il lettore `.ckpt` controlla nomi e forme dei tensori prima di caricare il
modello e converte i valori float16 in memoria, senza Python né file di pesi
derivati. Un test privato di basso su 11 s ha prodotto due MP3 in 201 s su CPU
con picco working set 318 MiB; la qualità resta in verifica d'ascolto. Il
motore SCNet a quattro tracce è ancora in laboratorio e ha lasciato il basso
nella traccia `other` sul campione ascoltato: CPU5 non è pronta.

Il sorgente pubblico non include modelli o audio. I termini del modello vanno
verificati prima dell'uso o del download. Vedere `THIRD_PARTY.md`.

## Profili del modulo

`stem-module profiles` espone un catalogo JSON versionato per le integrazioni
con la build predefinita, senza ONNX Runtime. Il vecchio `stems-rs` richiede
la feature `legacy-demucs` ed e' riservato alla diagnostica.
Con `specialist-bs` appare anche `cpu-bs-specialist` come profilo sperimentale
eseguibile su CPU con un checkpoint compatibile fornito separatamente.
Il profilo CPU a cinque tracce e Mega53 GPU a 53 tracce sono **progettati ma
non ancora eseguibili in questa crate**. Il motore attuale a sei tracce e'
solo diagnostico: l'ascolto reale ne ha respinto la qualita'. La presenza di
un profilo nel catalogo non significa che il suo motore, i pesi o la licenza
siano disponibili. Vedere [MODULE_CONTRACT.md](MODULE_CONTRACT.md) per
l'interfaccia generale audio-in/tracce-out e l'uso da applicazioni diverse.

Il modello Mega53 completo e' distinto dai checkpoint specialistici locali
per basso e chitarra. L'autore raccomanda almeno 16 GiB di **VRAM** per il
53-stem, non 16 GiB di RAM di sistema; questa raccomandazione non garantisce
una velocita' specifica. Nessun fallback CPU silenzioso e' previsto per il
profilo GPU. I pesi non sono inclusi e nessun download e' automatico.

La build predefinita compila soltanto la libreria e `stem-module`, senza il
motore Demucs/ONNX. Dopo aver configurato cache e temporanei nel proprio
progetto, usare `cargo build --locked --bin stem-module` e
`stem-module profiles`. La vecchia CLI diagnostica richiede
`cargo build --locked --features legacy-demucs --bin stems-rs`; questa
feature può scaricare ONNX Runtime **come dipendenza di build**, mai pesi
musicali. Le modalità CPU5 e GPU53 non si attivano con la feature legacy.

La **sola CLI diagnostica legacy** separa audio locale in sei tracce (`vocals`,
`drums`, `bass`, `guitar`, `piano`, `other`). Produce direttamente i sei MP3 e
`audio.mp3` (mix originale) a **320 kbit/s**, stereo, 44,1 kHz, con tag ID3v2.3.
Non crea file WAV, nemmeno intermedi: FFmpeg decodifica in PCM nella memoria
del processo Rust e la callback di Demucs ONNX manda i blocchi di stem a
FFmpeg/libmp3lame tramite pipe. Non contiene YouTube, testi o archivi e non
richiede Python. La guida di acquisizione del modello non scarica pesi in
automatico finche' i diritti non sono chiariti.

Il modulo Rust deve funzionare senza Python per i profili effettivamente
implementati. Per VoiceFollowing, l'obiettivo di distribuzione e' un pacchetto
base leggero che si estragga e si avvii senza includere il runtime Python.
L'uso normale deve restare sempre disponibile senza Python: avvio,
navigazione dell'archivio, scalette, importazione di un MP3, sua separazione
nelle tracce base, riproduzione dei brani gia' presenti e controlli del mixer.
Queste operazioni non possono richiedere un download Python o interrompere
l'ascolto. La separazione base richiede ancora un motore Rust di qualita'
verificata: il profilo CPU5 attuale non e' eseguibile.
Le dipendenze Python ancora presenti in questi percorsi vanno portate o
sostituite prima di distribuire la base. Solo una funzione avanzata scelta
esplicitamente dall'utente puo' proporre, prima di iniziare, l'acquisizione
separata dei componenti Python necessari; l'app deve mostrare dimensione,
tempo e progresso. Nessun download o installazione silenziosa. Questo non
significa che tutte le funzioni siano gia' portate in Rust. I pesi sono dati:
un profilo Rust richiede comunque un motore compatibile con la loro architettura, ancora da
implementare e verificare. Il test P40 con PyTorch e' un riferimento
diagnostico. Il profilo CPU puo' puntare a dipendenze Rust pure; il profilo
CUDA richiedera' driver e librerie NVIDIA native.

## Dipendenze e licenze

Il codice del motore Rust Demucs ONNX è incluso in `vendor/demucs-onnx`, con
licenza e attribuzione originali MIT. Occorrono inoltre il modello ONNX a sei
stem con sidecar JSON, un binario FFmpeg con `libmp3lame` e FFprobe. **Pesi,
audio e binari esterni non sono in questa cartella**: la licenza MIT dei
sorgenti non autorizza automaticamente a ridistribuirli. Vedere
`THIRD_PARTY.md` prima di creare un pacchetto eseguibile.

## Uso

Tutti i percorsi devono rimanere nella root del progetto, inclusi modello,
FFmpeg e FFprobe. La directory di uscita deve ancora non esistere. Questo
rifiuta la sovrascrittura di risultati e originali. Il programma usa CPU
(2 thread ONNX, batch 1); CUDA è non testato.

```powershell
stem-module profiles
# Solo per vecchie prove, con la feature legacy-demucs:
stems-rs separate <project-root> <source.mp3|wav|flac|m4a|webm|opus|mp4> <model.onnx> <output-dir> <artist> <title> <ffmpeg.exe> <ffprobe.exe>
```

Il modello richiede il file `.json` omonimo accanto a `.onnx`. Per conoscere
fonti e condizioni, usare `stems-rs models`, poi `stems-rs model-acquire
htdemucs_6s`: quest'ultimo richiede una conferma di lettura e indica il
download manuale dal sito del pubblicatore. `stems-rs model-check <root>
<model.onnx>` controlla la coppia locale e ne mostra gli hash. Vedere
[MODEL_ACQUISITION.md](MODEL_ACQUISITION.md). Il clic o la conferma non
concedono diritti sui pesi, e il download automatico di HTDemucs-6s resta
disabilitato. Gli ingressi WAV, FLAC, M4A, WebM, Opus o MP4
**preesistenti** vengono letti tramite pipe selezionando la prima traccia
audio; non e' presente alcuna funzione YouTube. Il limite corrente di PCM decodificato è 256 MiB (circa 12 minuti
stereo a 44,1 kHz); superarlo causa un errore prima dell'inferenza. I
processi e le cache della CLI sono confinati in `<project-root>/.runtime/stems-rs`.
La cartella di uscita contiene 7 MP3 verificati con FFprobe, `result.json` e
log FFmpeg. Il comando emette `VF_PROGRESS` con blocchi completati, totale e
tempo trascorso. In caso di successo nessun `.part` rimane.

Dopo un arresto forzato del processo, il supervisore puo' eseguire
`stems-rs cleanup-stage <project-root> <output-dir>` **solo dopo aver fermato
l'albero dei processi**. Il comando riconosce le directory parziali marcate
per quell'output, registra un manifest in `.runtime/stems-rs/cleanup-manifests`
e rimuove soltanto i file `*.mp3.part`. Conserva gli MP3 completati e i log;
non implementa ancora la ripresa del lavoro.

Per compilare, impostare `RUSTUP_HOME`, `CARGO_HOME`, `CARGO_TARGET_DIR`,
`TEMP`, `TMP`, `TMPDIR` e le cache su percorsi interni alla root del progetto.
Il crate upstream ha `ort/download-binaries`: durante una nuova build può
scaricare ONNX Runtime. Verificare che anche tale cache sia sul disco del
progetto. Nessuna toolchain o cache va creata sul disco C per questa build.

## Verifica

`cargo test --locked --offline --all-targets` e `cargo clippy --locked --offline
--all-targets -- -D warnings` controllano il sorgente. La prova isolata del
nuovo percorso con un MP3 sintetico di 8 secondi ha prodotto 7/7 MP3,
352.800 frame continui per traccia, zero WAV e zero `.part` residui; il tempo
è stato 19,98 s e il picco di working set campionato del processo con FFmpeg
927,9 MiB. Questa prova non valuta la qualità musicale né il limite di 8 GB
con VoiceFollowing in esecuzione. La CLI pubblica ha ripetuto la prova sintetica: 7 MP3, zero WAV e zero `.part`, 352.800 frame e 16,41 s parete.
Clippy e i test Cargo passano. Un estratto musicale locale preesistente di 11 s
ha prodotto 7 MP3 verificati, zero WAV e zero `.part`; l'originale e' rimasto
identico. Ripresa, annullamento e integrazione VoiceFollowing restano da verificare.

## Pesi usati nelle prove e diritti

Le prove locali hanno usato `htdemucs_6s.onnx`, conversione ONNX del modello
HTDemucs a sei sorgenti. Il modello originale e' attribuito al progetto Demucs
di Meta/Facebook Research e ad Alexandre Defossez e collaboratori; la
conversione ONNX e' pubblicata da HRSadeghi. Attribuzione tecnica e titolarita'
giuridica dei pesi sono questioni distinte. La licenza MIT di questa cartella
copre il codice, non concede diritti sui pesi.

L'artefatto ONNX usato nelle prove locali ha SHA-256
`8BF891F10EB208F6FD945F427C8E348DDDDEF38069D47B8AFB7D4AABC24BC15F`;
il sidecar JSON ha SHA-256
`C770B3A2C1583B555F6DA293C753547BAB5E52D3995432EA50EC72BAB510BCB0`.
Questi hash identificano i file provati, senza attestare da soli la loro
provenienza o una licenza. Vedere il
[checkpoint originale](https://huggingface.co/adefossez/HTDemucs-6s), la
[conversione ONNX](https://huggingface.co/HRSadeghi/demucs-onnx) e le
[dichiarazioni dell'autore sui pesi](https://github.com/facebookresearch/demucs/issues/327).

Al 8 dicembre 2026 e' stata preparata una richiesta di chiarimento e
autorizzazione per l'eventuale uso commerciale e distribuzione dei pesi.
**La richiesta attende la revisione dell'utente: non e' stata inviata e
nessuna autorizzazione e' stata ottenuta.** Non includere pesi in una release
finche' il titolare competente non abbia chiarito per iscritto i termini.

Altri pesi ONNX possono essere aggiunti al catalogo dopo una verifica distinta
di licenza, provenienza, sei ruoli audio, prestazioni e qualita'. La sola
presenza di un file compatibile con il parser non equivale a modello supportato.
La pubblicazione del solo sorgente si controlla con
`tools/verify-public-source.ps1`; l'integrazione nell'eseguibile VoiceFollowing
e l'eliminazione del suo runtime Python sono ancora lavori separati.

