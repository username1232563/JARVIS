# JARVIS extensions

Katalogen i `extensions/catalog.json` inneholder 50 planlagte utvidelser fordelt på system, produktivitet, stemme, media, web, kommunikasjon, intelligens, sikkerhet og smarthjem.

## Status

Katalogoppføring betyr ikke automatisk at funksjonen virker. Bruk `planned` for uferdig arbeid og `implemented` først når funksjonen har:

1. En konkret backend-handler i prosjektet.
2. Et definert og minst mulig tillatelsessett.
3. Validering av input og trygge feilstier.
4. Automatiske tester.
5. Synlig aktivering/deaktivering i JARVIS.
6. Godkjenningssteg for eksterne eller irreversible handlinger.

## Implementerte funksjoner

- `speech-output`: lokal Windows SAPI-tekst-til-tale.
- `pc-status`: les CPU-, RAM- og diskbruk, og NVIDIA GPU-status når `nvidia-smi` finnes. Ferdigheten er av som standard og må aktiveres i JARVIS.
- `app-launcher`: åpner Notisblokk, Kalkulator, Paint og Filutforsker via en fast liste. Ferdigheten er av som standard, og hver oppstart må godkjennes i Oppgaver.
- `file-search`: søk i JARVIS sitt eget begrensede tekstfil-arbeidsområde. Søket går ikke gjennom resten av PC-en.

## Sikkerhetsmodell

Hver extension beskriver `id`, `name`, `category`, `version`, `permissions` og `status`. Modellen kan foreslå en handling, men bare en registrert handler kan utføre den. Extensions skal ikke få vilkårlig shell-tilgang. Hemmeligheter skal lagres i Windows Credential Manager.

## Prioritert byggerekkefølge

1. Desktop Runtime + Extension Manager.
2. Filsøk og filbehandler med begrensede mapper.
3. Stemme inn/ut, varsler, notater, oppgaver og påminnelser.
4. Dokumenter, PDF, OCR og medieverktøy.
5. Nettsøk og offisielle konto-integrasjoner.
6. Telefoni/SMS via leverandør, med mottaker og handling bekreftet av brukeren.
7. Smarthjem og avanserte automatiseringer.

## Telefoni

Telefonsamtaler kan ikke opprettes av en lokal språkmodell alene. Det krever en støttet telefoni-leverandør, konto, nummer/abonnement og eventuelle kostnader. JARVIS skal alltid vise mottaker og formål og be om bekreftelse før den ringer. Ingen skjult oppringing.
