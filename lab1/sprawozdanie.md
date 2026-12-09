MIO - lab 1 - Michał Chrzanowski

Github repo: https://github.com/chrzanowskimichal/MIO.git

Aplikacja: Claude Code (w aplikacji Claude desktop) · Model: Claude Opus 5.5 · Poziom rozumowania: Medium

Końcowy raport: [exercise-summary.json](exercise-summary.json)

## 1. Jaki wynik zlecono, jakie zmiany były dozwolone i o jakie informacje do odbioru poproszono agenta?

Najpierw poprosiłem agenta o wyjaśnienie działania skryptu `describe_data.py` na podstawie `README.md` oraz przygotowanie środowiska potrzebnego do uruchomienia skryptu, testów i odczytania raportu. Nie trzeba było instalować żadnych bibliotek, bo projekt korzysta wyłącznie ze standardowej biblioteki Pythona.

W Etapie 1 zleciłem zapisanie raportu dla `data/exercise.csv` (w pierwszym poleceniu wkradła się literówka `result/`, którą od razu poprawiłem na zgodną z `README.md` ścieżkę `results/exercise-summary.json`) oraz odczytanie jego treści. Jako granice pracy wyznaczyłem zakaz modyfikowania kodu, danych oraz testów. Do odbioru poprosiłem o treść raportu, użyte dane wejściowe, wykonane polecenie, wynik procesu, wynik gotowego testu oraz informację o ewentualnych niewykonanych krokach. W Etapie 2 jedyną dozwoloną zmianą była modyfikacja jednej etykiety w kopii ćwiczeniowej `data/exercise.csv`.

## 2. Jak powstał raport? Wskaż wejście, polecenie, narzędzie, środowisko wykonania i wynik procesu. Dodaj link do końcowego raportu i wyjaśnij jego liczebności.

Końcowy raport znajduje się w pliku [exercise-summary.json](exercise-summary.json). Powstał po zmianie etykiety w Etapie 2 podczas uruchomienia z 11.11 o godz. 20:52:

* Wejście: `/Users/michal/studia/3 sem/mio - lab/lab1/project/data/exercise.csv` (skrót `input_sha256`: `80706ce8729207cf21932b40c542fed9849aa294c8254ce71a540c5849efada3`).
* Środowisko i narzędzie: interpreter Python `3.14.5` (`/opt/homebrew/opt/python@3.14/bin/python3.14`) uruchomiony lokalnie na macOS w katalogu `/Users/michal/studia/3 sem/mio - lab/lab1/project`. Model językowy (Claude Opus 5.5) przygotował komendę, aplikacja (Claude Code w Claude desktop) wykonała ją przez narzędzie `Bash`, a komputer zapisał wynik na dysku.
* Wykonane polecenie:
  `python3 describe_data.py --data data/exercise.csv --out results/exercise-summary.json`
* Wynik procesu:
  `Report saved: /Users/michal/studia/3 sem/mio - lab/lab1/project/results/exercise-summary.json`
  `Messages: 8; labels: {'ham': 4, 'spam': 4}`
  `exit status: 0`

Raport zlicza 8 wiadomości z `exercise.csv` i dzieli je na 4 `ham` oraz 4 `spam`. Przed zmianą etykiety proporcja wynosiła 5 `ham` i 3 `spam`, a po zamianie etykiety rekordu `exercise-008` z `ham` na `spam` liczba wiadomości w obu klasach się wyrównała.

## 3. Który fragment dokumentacji lub kodu wyjaśniłeś? Podaj plik i miejsce, własne wyjaśnienie oraz mały przypadek: przewidywanie, sposób sprawdzenia i wniosek.

Analizowałem dokumentację `README.md` oraz plik metadanych `project/data/manifest.json` (wpisy opisujące źródła i sumy kontrolne zbiorów danych). Plik `manifest.json` służy wyłącznie do dokumentowania pochodzenia danych i ich sum kontrolnych, natomiast sam skrypt `describe_data.py` w ogóle z niego nie korzysta podczas liczenia wiadomości.

W sesji nie zapisałem osobnego przypadku z jawnym przewidywaniem przed odpowiedzią agenta. Rozmowa wyglądała tak: zapytałem agenta o rolę `manifest.json`, agent odpowiedział na podstawie kontekstu projektu (bez wywoływania narzędzi), po czym sformułowałem własny wniosek, że w takim razie modyfikacje pliku można wykrywać poprzez porównanie sumy kontrolnej w raporcie lub względem manifestu, a agent doprecyzował ograniczenia tego podejścia.

## 4. Jak uruchomiono gotowy test, jaki był wynik i czego dotyczyło sprawdzenie?

Agent uruchomił gotowy test za pomocą narzędzia `Bash` poleceniem:

```bash
cd "/Users/michal/studia/3 sem/mio - lab/lab1/project" && python3 -m unittest discover -s tests -v; echo "exit status: $?"; ls result/
```

Wynik procesu:

```text
test_cli_writes_expected_counts (test_report.ReportTest.test_cli_writes_expected_counts)
The CLI saves a report for the intended input with counts 3 / 2 / 1. ... ok

----------------------------------------------------------------------
Ran 1 test in 0.037s

OK
exit status: 0
exercise-summary.json
```

Test (`test_cli_writes_expected_counts` w `tests/test_report.py`) uruchamia skrypt na małym, sztucznym zestawie 3 wiadomości (2 `ham`, 1 `spam`) i zapisuje wynik w katalogu tymczasowym, porównując strukturę wyjściowego JSON-a oraz zliczenia `3 / 2 / 1`.

## 5. Jaką etykietę zmieniono w etapie 2? Jakiej zmiany liczebności oczekiwałeś, jakie operacje wybrałeś i dlaczego? Porównaj wynik przed zmianą i po nowym wykonaniu.

Wybór wiadomości do edycji pozostawiłem agentowi, który w pliku `data/exercise.csv` zmienił etykietę rekordu `exercise-008` z `ham` na `spam`. Przewidywanie nowej proporcji (4 `ham` i 4 `spam`) oraz propozycję kroków podał w sesji agent przed ponownym uruchomieniem, a ja zatwierdziłem wykonanie samego skryptu.

Wybrałem ponowne uruchomienie wyłącznie skryptu `describe_data.py` na zmodyfikowanym `data/exercise.csv`, bez powtarzania testu jednostkowego. Kod programu nie był zmieniany, więc test na sztucznych danych dałby ten sam wynik, a jedyną potrzebną operacją było przeliczenie raportu na nowych danych. Przed zmianą raport pokazywał 8 wiadomości w układzie 5 `ham` i 3 `spam`, a po edycji `exercise-008` łączna liczba wiadomości pozostała równa 8, zmienił się skrót `input_sha256` pliku wejściowego, a proporcje klas zmieniły się na 4 `ham` i 4 `spam`.