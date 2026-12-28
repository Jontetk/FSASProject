# Vision — FSASProject

![Flödesschema](flowchart.png)

Dokumentet beskriver projektets **långsiktiga vision**, **problemområde**,
**målbild** och **framtida utveckling/färdriktning**. Resten stödjer dessa:
status mot visionen, avgränsning och definition of done.

## 1. Långsiktig vision

FSASProject ska bli ett kommandoradsverktyg som på ett snabbt och begripligt sätt visar
**hur exponerad ett lösenord, ett användarnamn eller en e-postadress redan är** i kända
läckage, och som dessutom kan ge en konkret åtgärd: *byt till det här lösenordet istället*.

Verktyget ska fungera i två lägen:

* **Online** — jämför mot publika breach-API:er (HaveIBeenPwned och ProxyNova COMB) samt lokala wordlists i en `wordlists/`-mapp.
* **Offline** — jämför bara mot lokala wordlists i en `wordlists/`-mapp, utan nätverk.


## 2. Problemområde

**Problemet.** Lösenord och identiteter läcker kontinuerligt från tjänster, och de hamnar i
samlingar som används för credential stuffing och dictionary-attacker. Den enskilda
användaren har samtidigt mycket dålig insikt: de vet sällan om just deras lösenord,
användarnamn eller e-postadress redan är offentlig, och ännu sällare vet de vad de ska göra
åt det.

Problemet har tre delar som projektet riktar in sig på:

1. **Okunskap om exponering.** "Är mitt lösenord redan ute?" är en fråga de flesta inte kan
   besvara själva. Idag finns källorna (HIBP, COMB-samlingar) men de är spridda, generiska
   och kräver att man vet vad man ska fråga och hur man tolkar svaret.
2. **Gissningsbarhet utan en specifik läcka.** Ett lösenord som finns i en vanlig wordlist är
   svagt även om ingen enskild läcka nämner det. Verktyg som bara svarar "hittades inte i en
   breach" ger en falsk trygghet.
3. **Brist på handling.** En siffra ("12 345 förekomster") är inte en åtgärd. Utan en varning
   och ett konkret förslag till bättre lösenord stannar kunskapen hos den som redan bryr sig.


**Problemformulering.** *Ge vem som helst, med en enda inmatning och utan egna API-nycklar,
en samlad bild av hur exponerat värdet redan är — från flera källor, online eller helt
offline — och en tydlig varning med ett bättre alternativ när det är det.*

## 3. Målbild

Målbilden är att verktyget, i båda lägena, ska gå från *fråga* till *beslut* i en omgång.

**Önskat slutläge**

* En användare skriver ett lösenord, ett användarnamn eller en e-postadress och får inom
  sekunder en bedömning: exponerat / sannolikt gissningsbart / ingen träff.
* Bedömningen kommer från flera källor som körs parallellt, och varje källa redovisas
  separat så att man kan se *varifrån* informationen kommer.
* `--offline` är ett fullvärdigt alternativ, inte en placeholder: samma typ av svar utan
  nätverk.
* När inmatningen är svag eller exponerad skrivs ett förslag på ett lösenord som uppfyller
  de angivna kraven (längd, teckenklasser, inte träff i någon wordlist).
* Resultatet kan sparas till en fil för att visas eller jämföras senare, men inget sparas
  utan användarens uttryckliga val.

**Mätbara framgångskriterier**

| Kriterium | Mål |
| --- | --- |
| Integritet | Inga API-nycklar, inga hemligheter i repositoriet, HIBP-frågen skickar endast 5 tecken av hashen |
| Tillgänglighet | Fungerar utan nätverk i offline-läge, utan installation utöver `requirements.txt` |
| Tydlighet | Output som en icke-teknisk person kan tolka: antal per källa + en varningsrad |
| Handling | Minst ett lösenordsförslag som uppfyller kraven när inmatningen flaggas |
| Robusthet | En källa som fallerar (timeout/429) ger ett fält med "okänt" i stället för att krascha |


## 4. Funktioner i visionen och var vi idag

| # | Funktion i flödet | Vad det innebär | Status i koden |
| --- | --- | --- | --- |
| 1 | Generera lösenord? | Verktyget kan också *ta fram* ett lösenord istället för att bara kontrollera ett | Finns |
| 2 | Ange längd, specialtecken och generera | Generator med parametrar: längd och specialtecken | Finns |
| 3 | Ange användarnamn, lösenord eller epost | En inmatning som kan vara lösenord, e-post eller användarnamn | Finns |
| 4 | Kolla mot vanliga lösenordsregler | Lokala regler: min längd, saknad stor bokstav/siffra/specialtecken, vanliga mönster | Delvis (min längd, stor bokstav, siffra och specialtecken finns; vanliga mönster saknas) |
| 5 | Kör offline? | Växla mellan lokalt läge och API-läge | Finns (`--offline` skippar båda API:erna; wordlists och lösenordsregler körs ändå) |
| 6 | Gå igenom varje wordlist i mappen `wordlists` | Iterera lokala ordlistor och räkna träffar per lista | Finns (filerna direkt i `wordlists/` scannas parallellt, första träffen per fil rapporteras med filnamn och radnummer; undermappar ignoreras) |
| 7 | Finns indatan i wordlisten? / Kör vidare ändå? | Träff i en lista stoppar inte nödvändigtvis resten av kontrollerna | Finns (en träff avbryter inga andra kontroller; efter avslutad omgång frågas om en ny kontroll ska göras) |
| 8 | Jämför mot HIBP password API | SHA-1 k-anonym range-fråga | Finns |
| 9 | Jämför mot proxynova comb | Exakta träffar och listor som *innehåller* värdet | Finns |
| 10 | Hittat indatan? | Sammanfatta om någon källa gav träff | Delvis (antal per källa skrivs ut; `checkFailed` samlar bedömningen som avgör om en ny omgång frågas, men ingen samlad varningsrad skrivs ut) |
| 11 | Spara information om indata till fil? | Valbar rapport till fil utöver terminalen | Finns |
| 12 | Skriv ut ID-krav / fynd i terminal | Tydlig rapport: vad som hittades + vilka krav ett nytt lösenord bör uppfylla | Finns (API-resultat, wordlist-resultat, lösenordsregler och varningar) |
| 13 | Blev det varningar? / Börja om? | Varningsnivå och omgångsloop för att kontrollera fler värden | Finns (varningsnivå per regel; omgångsloopen frågar "restart (Y/n)?" när värdet inte klarade alla kontroller) |

## 5. Avgränsning: mål och icke-mål

**Mål**

* En enda inmatning → en samlad bild från flera källor, parallellt.
* Ingen inloggning, inga API-nycklar, inga hemligheter i repositoriet.
* Offline-läge som fungerar helt utan nätverk (visar värdet av de lokala wordlists).
* Tydlig, rakt text-baserad output som är lätt att läsa och lätt att testa.
* Förslag på bättre lösenord när inmatningen är svag eller redan läckt.


## 6. Definition of done för visionen

* [x] `python main.py --offline` ger ett meningsfullt resultat utan nätverk.
* [x] `python main.py` ger resultat från både COMB, HIBP och wordlists.
* [ ] Träffar redovisas per källa plus en samlad varningsrad.
* [x] Ett genererat lösenord kan skrivas ut och testas.
* [x] Rapport kan sparas till fil utan att terminalutskriften ändras.
* [x] Parsning och matchning testas i `tests/` med mockade svar (även wordlist-matchningen, mot
  tillfälliga wordlist-filer).
