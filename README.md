<p align="center">
  <img src="docs/icon.png" alt="ISA Calculator - icon" width="180"/>
</p>

# ISA Calculator (macOS)

![License: MIT](https://img.shields.io/badge/license-MIT-blue)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Qt](https://img.shields.io/badge/Qt-PySide6-41cd52?logo=qt&logoColor=white)
![Platform](https://img.shields.io/badge/platform-macOS%2011%2B-000000?logo=apple&logoColor=white)

**Calcolatore dell'atmosfera standard internazionale (ISO 2533) per macOS**

Applicazione desktop nativa per macOS, scritta in Python con **PySide6** (Qt 6),
distribuibile come bundle `.app` autoconsistente: l'utente la lancia con un
doppio click, **senza dover installare Python**.

Questa e' la versione macOS del progetto; esiste anche una
[versione GTK4 per Linux/Arch](https://github.com/braucci/isa-calculator).

[Cosa fa](#cosa-fa) · [Installazione](#installazione) · [Costruzione del bundle](#costruzione-del-bundle-app) · [Modello fisico](#modello-fisico) · [Architettura](#architettura)

---

## Cosa fa

Data una quota geopotenziale **h** nell'intervallo [0, 20 000] m, calcola:

| Grandezza             | Simbolo            | Unità SI    | Unità ausiliarie |
|-----------------------|--------------------|-------------|------------------|
| Temperatura           | *T*                | K           | °C               |
| Pressione             | *p*                | Pa          | kPa              |
| Rapporto di pressione | *δ = p/p₀*         | —           |                  |
| Densità               | *ρ*                | kg/m³       |                  |
| Densità relativa      | *σ = ρ/ρ₀*         | —           |                  |
| Velocità del suono    | *a*                | m/s         |                  |
| Viscosità dinamica    | *μ* (Sutherland)   | Pa·s        |                  |

Nel pannello inferiore sono tracciati i profili verticali *T(h)*, *p(h)*, *ρ(h)*
fino a 20 km, con un marker colorato che segue in tempo reale la quota selezionata.

### Schermata

![Schermata principale](docs/screenshot.png)

*Stato a h = 8 000 m. Pannello superiore: controlli a sinistra, grandezze
calcolate a destra. Pannello inferiore: i tre profili con i marker.*

---

## Installazione

### Per l'utente finale (app già costruita)

Se hai scaricato il file `ISA-Calculator-1.0.0.dmg` dalla pagina
[Releases](https://github.com/braucci/isa-calculator-macos/releases):

1. Apri il `.dmg` con un doppio click
2. Trascina **ISA Calculator** nella cartella **Applicazioni**
3. Al primo avvio, macOS potrebbe mostrare l'avviso *"sviluppatore non
   identificato"* (l'app non è firmata con un certificato Apple a pagamento).
   Per aprirla comunque: **click destro sull'icona → Apri → Apri**. Va fatto
   **una sola volta**; dai lanci successivi si apre normalmente.

### Per lo sviluppatore (esecuzione dai sorgenti)

```bash
# 1. Clona il repository
git clone https://github.com/braucci/isa-calculator-macos.git
cd isa-calculator-macos

# 2. (consigliato) Crea un ambiente virtuale isolato
python3 -m venv .venv
source .venv/bin/activate

# 3. Installa le dipendenze
python3 -m pip install -r requirements.txt

# 4. Esegui l'app direttamente
python3 src/main.py
```

---

## Costruzione del bundle `.app`

> **Nota didattica — "compilare" Python.**
> PyInstaller **non** traduce il Python in linguaggio macchina come farebbe un
> compilatore C++. Quello che fa è creare un *bundle autoconsistente*: dentro
> il file `.app` impacchetta una copia dell'interprete Python, tutte le
> librerie usate (PySide6, le librerie Qt in C++, Matplotlib) e il tuo codice.
> L'interpretazione del Python continua ad avvenire, ma è interna e invisibile:
> l'utente vede solo un'icona da cliccare. Il prezzo di questa comodità è la
> dimensione del bundle (≈ 150–250 MB, perché contiene Python + Qt completi).

### Prerequisiti

```bash
python3 -m pip install -r requirements.txt
```

Questo installa anche `pyinstaller`, necessario per la build.

### Build in un comando

```bash
cd packaging
./build_macos.sh            # costruisce ISA Calculator.app
./build_macos.sh --dmg      # costruisce anche il .dmg distribuibile
```

Lo script esegue automaticamente:

1. verifica delle dipendenze;
2. generazione dell'icona `.icns` dalle dimensioni multiple (via `sips` e
   `iconutil`, strumenti nativi di macOS);
3. build del bundle con PyInstaller secondo la ricetta `isa-calculator.spec`;
4. (con `--dmg`) creazione dell'immagine disco distribuibile.

Al termine troverai:

```
packaging/dist/ISA Calculator.app        <- il bundle, pronto al doppio click
packaging/ISA-Calculator-1.0.0.dmg       <- (solo con --dmg) il distribuibile
```

Per provare il bundle appena costruito:

```bash
open "dist/ISA Calculator.app"
```

### Build manuale (senza lo script)

Se preferisci capire ogni passaggio:

```bash
cd packaging

# 1. Icona: genera le risoluzioni e converti in .icns
mkdir isa-calculator.iconset
sips -z 512 512 icon_1024.png --out isa-calculator.iconset/icon_512x512.png
cp icon_1024.png               isa-calculator.iconset/icon_512x512@2x.png
# ... (lo script fa tutte le dimensioni; qui è abbreviato)
iconutil -c icns isa-calculator.iconset -o isa-calculator.icns

# 2. Build
pyinstaller isa-calculator.spec --noconfirm
```

---

## Firma e notarizzazione (opzionale)

L'app costruita come sopra **non è firmata**. Funziona perfettamente sul tuo
Mac, ma quando viene scaricata da internet su un altro Mac, Gatekeeper la
blocca al primo avvio (risolvibile con click destro → Apri).

Per una distribuzione *senza attriti* servono:

- un account **Apple Developer** (≈ 99 USD/anno);
- la **firma** del bundle con il tuo certificato (`codesign`);
- la **notarization** presso Apple (`notarytool`).

Questi passaggi esulano da questa guida di base, ma il file
`isa-calculator.spec` è già predisposto: basta valorizzare `codesign_identity`
e `entitlements_file` per integrarli nella build.

---

## Modello fisico

Modello ISA fino a 20 km, in due regioni:

### Troposfera (0 ≤ h ≤ 11 000 m)

Lapse rate costante *a* = −0.0065 K/m. Dalla legge idrostatica accoppiata
all'equazione di stato dei gas perfetti:

```
T(h)   = T₀ + a h
p/p₀   = (T/T₀) ^ (-g₀ / (a R))
ρ/ρ₀   = (T/T₀) ^ (-g₀ / (a R) - 1)
```

### Bassa stratosfera (11 000 < h ≤ 20 000 m)

Regione isoterma a *T* = 216.65 K, con decadimento esponenziale:

```
T(h)    = T_TP
p/p_TP  = exp(-g₀ (h - h_TP) / (R T_TP))
ρ/ρ_TP  = p/p_TP
```

### Velocità del suono e viscosità

```
a   = √(γ R T),  γ = 1.4
μ   = μ_ref · (T/T_ref)^(3/2) · (T_ref + S)/(T + S)   (Sutherland)
```

Costanti ISO 2533: *g₀* = 9.80665 m/s², *R* = 287.05287 J/(kg·K),
*T₀* = 288.15 K, *p₀* = 101 325 Pa, *ρ₀* = 1.225 kg/m³.

---

## Architettura

```
isa-calculator-macos/
├── src/
│   ├── atmosphere.py     # Motore fisico (libreria pura, identica alla versione Linux)
│   └── main.py           # Interfaccia PySide6 (Qt 6)
│
├── packaging/
│   ├── isa-calculator.spec   # Ricetta di build PyInstaller
│   ├── build_macos.sh        # Script di build automatico
│   ├── isa-calculator.svg    # Icona vettoriale sorgente
│   └── icon_1024.png         # Icona rasterizzata 1024px (input per .icns)
│
├── docs/
│   ├── icon.png
│   └── screenshot.png
│
├── requirements.txt
├── LICENSE
└── README.md
```

Il motore fisico `atmosphere.py` è **identico, byte per byte**, a quello della
versione GTK4 per Linux. È la dimostrazione pratica del principio di
separazione fra modello e interfaccia: cambiando completamente il toolkit
grafico (da GTK a Qt), la fisica non cambia di una virgola.

### Uso come libreria

```python
from atmosphere import compute

s = compute(8000.0)
print(f"A 8 km: T = {s.temperature:.2f} K, p = {s.pressure:.1f} Pa")

# Numero di Mach corrispondente a una velocità data
V = 250.0  # m/s
print(f"Mach a 8 km con V={V} m/s: {V / s.sound_speed:.3f}")
```

---

## Perché PySide6 e non PyQt6

Entrambi sono binding Python di Qt 6 e hanno API quasi identiche. La differenza
sta nella **licenza**:

- **PyQt6**: GPL v3 (oppure licenza commerciale a pagamento). Un'app costruita
  con PyQt6 deve essere distribuita sotto GPL.
- **PySide6**: LGPL v3. È il binding ufficiale di The Qt Company. Permette di
  distribuire l'app sotto licenze più libere (qui MIT), purché le librerie Qt
  restino sostituibili dinamicamente.

Per un progetto pubblico e didattico, PySide6 mantiene aperte tutte le opzioni
future senza vincoli di licenza propaganti.

---

## Licenza

Distribuito sotto licenza **MIT**. Vedi [`LICENSE`](LICENSE).
Le dipendenze mantengono le proprie licenze (PySide6: LGPL v3; Matplotlib: BSD).

---

## Crediti

Sviluppato da **Biagio Raucci** ([@braucci](https://github.com/braucci)),
ingegnere aerospaziale e professore di Costruzioni Aeronautiche.

Riferimenti:

- ISO 2533:1975, *Standard Atmosphere*
- ICAO Doc 7488/3, *Manual of the ICAO Standard Atmosphere*
- J. D. Anderson, *Introduction to Flight*, McGraw-Hill
