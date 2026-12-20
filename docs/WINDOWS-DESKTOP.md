# Windows desktop-app (.exe)

## Produktkrav

JARVIS skal leveres som en installert Windows-app, ikke som en nettleserbasert tjeneste. React/Vite kan fortsatt brukes til grensesnittet, men pakkes inn i en desktop-runtime.

## Målarkitektur

- **Desktop shell:** Electron som første Windows-pakkeløsning, med lokal renderer og låst ned preload-bridge.
- **UI:** eksisterende React-grensesnitt bygges til statiske filer og lastes av desktop-shell.
- **Backend:** FastAPI kjøres som en separat lokal prosess, senere pakket som en Windows-binær med PyInstaller.
- **AI:** Ollama kjører lokalt som egen tjeneste; JARVIS kontrollerer status og gir tydelige feilmeldinger.
- **Data:** SQLite, innstillinger og arbeidsområde lagres under `%LOCALAPPDATA%\\JARVIS`, ikke i installasjonsmappen.
- **Extensions:** manifest-basert katalog, tillatelsesmodell og godkjenningskø. Ikke last inn vilkårlig kode fra internett.

## Sikkerhetskrav

- `contextIsolation: true`, `nodeIntegration: false`, sandbox aktivert.
- Renderer får ingen direkte tilgang til Node eller vilkårlige kommandoer.
- Kun en smal, validert preload-API kan kalles fra UI.
- Backend bindes kun til loopback og bør bruke lokal autentisering/tilfeldig sesjonstoken før desktop-beta.
- Eksterne handlinger og filendringer krever tillatelse/godkjenning.
- Hemmeligheter lagres i Windows Credential Manager; aldri i Git eller klartekstkonfigurasjon.

## Leveransetrinn

1. Legg til Electron shell og utviklingsmodus.
2. Server produksjons-UI lokalt fra desktop-prosessen/backend uten ekstern nettleser.
3. Start og stopp backend-prosessen kontrollert fra desktop-shell.
4. Pakk backend med PyInstaller og bygg Windows-installer med electron-builder i GitHub Actions.
5. Test installasjon, oppdatering, avinstallasjon, datalagring, oppstart uten Ollama og oppstart med Ollama.
6. Signer installasjonsfilen før offentlig distribusjon.

## Status

Dette dokumentet beskriver målarkitekturen. Det finnes foreløpig ikke en ferdig eller testet `.exe`-installer. Den bygges først når backend-livssyklus, lokal UI-serving og Windows-pakking er implementert og testet.
