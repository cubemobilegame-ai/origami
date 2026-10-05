# ORIGAMI: Papierowe Dusze / Paper Spirits (Cube Mobile Games)

Gra logiczna o składaniu papieru: 600 poziomów w 12 światach, kolekcja duszków, 14 papierów washi, muzyka generowana na żywo. PL/EN, telefon (pion) i tablet.

- Pakiet: `com.cubemobilegames.origami`
- `projekt.zip` – cała aplikacja Flutter (gra w `assets/web/index.html`, reklamy w `config/reklamy.json`).
- Po każdej zmianie `projekt.zip` GitHub Actions sam buduje AAB (do Sklepu Play) i APK (do testów).
  Wyniki: zakładka **Actions** → ostatnie uruchomienie → **Artifacts**.

Wymagane sekrety (Settings → Secrets and variables → Actions):
`KEYSTORE_BASE64`, `KEYSTORE_PASSWORD`, `KEY_ALIAS`, `KEY_PASSWORD` (plik SEKRETY_ORIGAMI.txt – trzymany poza GitHubem).

Reklamy: na razie testowe identyfikatory Google – przed wydaniem wpisz prawdziwe w `config/reklamy.json`.
