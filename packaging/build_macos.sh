#!/usr/bin/env bash
#
# build_macos.sh - Costruzione completa di ISA Calculator.app su macOS
# ---------------------------------------------------------------------
# Esegue, in ordine:
#   1. Verifica delle dipendenze
#   2. Generazione dell'icona .icns dal PNG 1024x1024
#   3. Build del bundle .app con PyInstaller
#   4. (opzionale) Creazione del .dmg distribuibile
#
# Uso:
#   cd packaging/
#   ./build_macos.sh           # costruisce solo il .app
#   ./build_macos.sh --dmg     # costruisce anche il .dmg
#
# Prerequisiti (installati una volta sola):
#   python3 -m pip install --user PySide6 matplotlib pyinstaller

set -e   # esci al primo errore

APP_NAME="ISA Calculator"
ICON_PNG="icon_1024.png"
ICON_ICNS="isa-calculator.icns"

echo "============================================"
echo "  Build di ${APP_NAME} per macOS"
echo "============================================"

# --- 1. Verifica dipendenze ------------------------------------------------
echo "[1/4] Verifica delle dipendenze Python..."
python3 -c "import PySide6"     2>/dev/null || { echo "ERRORE: PySide6 non installato. Esegui: pip install PySide6"; exit 1; }
python3 -c "import matplotlib"  2>/dev/null || { echo "ERRORE: matplotlib non installato. Esegui: pip install matplotlib"; exit 1; }
command -v pyinstaller >/dev/null 2>&1      || { echo "ERRORE: pyinstaller non installato. Esegui: pip install pyinstaller"; exit 1; }
echo "      Tutte le dipendenze sono presenti."

# --- 2. Generazione icona .icns -------------------------------------------
echo "[2/4] Generazione dell'icona .icns..."
if [[ ! -f "${ICON_PNG}" ]]; then
    echo "ERRORE: ${ICON_PNG} non trovato nella cartella packaging/."
    exit 1
fi

# macOS richiede un .iconset con piu' risoluzioni, poi iconutil lo converte
ICONSET_DIR="isa-calculator.iconset"
rm -rf "${ICONSET_DIR}"
mkdir -p "${ICONSET_DIR}"

# Generiamo tutte le dimensioni richieste da Apple con sips (tool nativo macOS)
sips -z 16 16     "${ICON_PNG}" --out "${ICONSET_DIR}/icon_16x16.png"      >/dev/null
sips -z 32 32     "${ICON_PNG}" --out "${ICONSET_DIR}/icon_16x16@2x.png"   >/dev/null
sips -z 32 32     "${ICON_PNG}" --out "${ICONSET_DIR}/icon_32x32.png"      >/dev/null
sips -z 64 64     "${ICON_PNG}" --out "${ICONSET_DIR}/icon_32x32@2x.png"   >/dev/null
sips -z 128 128   "${ICON_PNG}" --out "${ICONSET_DIR}/icon_128x128.png"    >/dev/null
sips -z 256 256   "${ICON_PNG}" --out "${ICONSET_DIR}/icon_128x128@2x.png" >/dev/null
sips -z 256 256   "${ICON_PNG}" --out "${ICONSET_DIR}/icon_256x256.png"    >/dev/null
sips -z 512 512   "${ICON_PNG}" --out "${ICONSET_DIR}/icon_256x256@2x.png" >/dev/null
sips -z 512 512   "${ICON_PNG}" --out "${ICONSET_DIR}/icon_512x512.png"    >/dev/null
cp "${ICON_PNG}"                       "${ICONSET_DIR}/icon_512x512@2x.png"

iconutil -c icns "${ICONSET_DIR}" -o "${ICON_ICNS}"
rm -rf "${ICONSET_DIR}"
echo "      Icona ${ICON_ICNS} creata."

# --- 3. Build con PyInstaller ----------------------------------------------
echo "[3/4] Build del bundle .app con PyInstaller..."
# Pulizia build precedenti
rm -rf build dist
pyinstaller isa-calculator.spec --noconfirm
echo "      Bundle creato: dist/${APP_NAME}.app"

# --- 4. (opzionale) Creazione .dmg -----------------------------------------
if [[ "$1" == "--dmg" ]]; then
    echo "[4/4] Creazione del .dmg distribuibile..."
    DMG_NAME="ISA-Calculator-1.0.0.dmg"
    rm -f "${DMG_NAME}"

    # Cartella temporanea con l'app + link ad Applicazioni
    STAGING="dmg_staging"
    rm -rf "${STAGING}"
    mkdir -p "${STAGING}"
    cp -R "dist/${APP_NAME}.app" "${STAGING}/"
    ln -s /Applications "${STAGING}/Applications"

    hdiutil create -volname "${APP_NAME}" \
                   -srcfolder "${STAGING}" \
                   -ov -format UDZO \
                   "${DMG_NAME}"
    rm -rf "${STAGING}"
    echo "      DMG creato: ${DMG_NAME}"
else
    echo "[4/4] (.dmg saltato; usa './build_macos.sh --dmg' per crearlo)"
fi

echo "============================================"
echo "  COMPLETATO"
echo "  Il bundle e' in: dist/${APP_NAME}.app"
echo "  Per provarlo:    open 'dist/${APP_NAME}.app'"
echo "============================================"
