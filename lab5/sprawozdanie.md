MIO - lab 5 - Michał Chrzanowski

Github repo: https://github.com/chrzanowskimichal/MIO.git

Aplikacja agenta: Claude Code (aplikacja desktopowa, karta Code) · Model językowy: Claude Sonnet 5.5 · Poziom rozumowania: Medium

# Rozpoznawanie odręcznie zapisanych cyfr — prototyp

## 1. Podejście i decyzje

Każdy obraz 8×8 pikseli w skali szarości jest zamieniany na wektor 64 liczb znormalizowanych przez podzielenie wartości pikseli przez 255, bez augmentacji danych. Na 600 obrazach ze zbioru `train.csv` porównałem dwa modele, dobierając ustawienia wyłącznie na 200 obrazach z `validation.csv`. W zaakceptowanym planie przyjąłem regułę wyboru opartą na dokładności (accuracy) na walidacji oraz przewadze prostszego k-NN w razie remisu między rodzinami modeli, natomiast agent dopisał w `train.py` dodatkowe rozstrzyganie remisów wewnątrz rodziny przez macro-F1.

| Model | Najlepsze ustawienie | Walidacja | Macro-F1 |
|---|---|---|---|
| k-NN | `k=1` | 193/200 (96,5%) | 0,965 |
| SVM RBF | `C=10`, `gamma=0.3` | 196/200 (98,0%) | 0,980 |

Wybrałem **SVM z jądrem RBF (`C=10`, `gamma=0.3`)**. Alternatywą był **k-NN**, który jest prostszy i pozwala tłumaczyć pomyłki przez podgląd najbliższych sąsiadów, ale na walidacji rozpoznał o 3 obrazy mniej (193/200 wobec 196/200). Przewaga 3 obrazów na próbie 200 przykładów nie jest silnym dowodem statystycznym (SVM wygrywa na 5 obrazach, k-NN na 2, a dokładny test McNemara daje $p \approx 0{,}45$), więc o wyborze SVM zadecydowała ustalona wcześniej reguła. Pełne wyniki przeszukiwania siatki znajdują się w [results/validation_grid.csv](results/validation_grid.csv).

Zapisany plik `models/model.joblib` zawiera model uczony wyłącznie na 600 obrazach treningowych, bez douczania na walidacji, dzięki czemu na zbiorze testowym oceniany jest dokładnie ten sam model, który wybrano w walidacji.

## 2. Współpraca z agentem

Pracę podzieliłem na kolejne kroki: najpierw kontrola danych i środowiska oraz przygotowanie planu bez pisania kodu, potem akceptacja planu, implementacja, wybór modelu na walidacji i jednorazowy test końcowy.

Zlecenie przekazane agentowi na początku sesji przed implementacją:

> Przeczytaj `lab-5-assignment.md` oraz `project/README.md`. Sprawdź środowisko Pythona oraz zawartość `project/data/` (bez otwierania i podglądania rekordów z `test.csv` — możesz sprawdzić tylko jego istnienie i sumę SHA-256 względem `manifest.json`).
>
> Zweryfikuj:
> 1. Liczbę rekordów i rozkład klas w `train.csv` (600) i `validation.csv` (200), unikalność `image_id` oraz brak części wspólnych między zbiorami.
> 2. Wymiary, tryb kolorów (8-bit skala szarości) i zakres wartości pikseli przykładowych obrazów z `train.csv`.
> 3. Czy dane z `train.csv` i `validation.csv` mają dodatkowy podział na autorów (zwróć uwagę na informację w README o `optdigits.tra` vs `optdigits.tes`).
>
> Na tej podstawie zaproponuj krótki plan implementacji z porównaniem dwóch modeli na zbiorze walidacyjnym. Zatrzymaj się przed pisaniem kodu i czekaj na moją akceptację planu.

**Uzasadnienie zakresu:** nie chciałem od razu generować kodu, zanim nie upewnię się, jakie biblioteki są dostępne i jak wyglądają pliki na dysku. W zleceniu zapisałem też zakaz otwierania `test.csv` aż do wyboru modelu, żeby nie sugerować się wynikami testowymi przy podejmowaniu decyzji.

**Moment wykorzystania feedbacku:** wstępna kontrola środowiska i danych wykazała, że w katalogu nie ma ścieżki `project/` (dane leżą w `lab-5-data/`), brakuje `numpy` i `scikit-learn`, a zbiory `train.csv` i `validation.csv` pochodzą ze wspólnego pliku `optdigits.tra` i nie rozdzielają autorów pisma. Na tej podstawie agent poprawił ścieżki w planie, dopisał instalację pakietów do lokalnego `.venv` (na co wyraziłem zgodę przed rozpoczęciem kodowania) oraz uwzględnił brak podziału autorów w ograniczeniach wyniku.

## 3. Wyniki i omówienie pomyłek

Ocenę końcową na `test.csv` uruchomiłem raz po zamrożeniu wyboru modelu i po tym sprawdzeniu nie zmieniałem już nic w kodzie ani ustawieniach.

Model osiągnął **197/200 poprawnych rozpoznań (98,5%), 3 błędy oraz macro-F1 = 0,985** (95% przedział ufności Wilsona to około 95,7–99,5%). Szczegóły zapisano w plikach [results/test_metrics.json](results/test_metrics.json), [results/test_confusion.csv](results/test_confusion.csv) oraz [results/test_predictions.csv](results/test_predictions.csv).

![Błędne rozpoznania](results/test_errors.png)

| `image_id` | Prawda → predykcja | Obserwacja wizualna obrazu 8×8 |
|---|---|---|
| `digit-09e2a05d6bd2` | 7 → 9 | Górna część cyfry tworzy łuk zbliżony do zamkniętej pętli typowej dla 9. |
| `digit-4c5c0534e4b8` | 3 → 9 | Górny brzuszek cyfry jest niemal domknięty po lewej stronie, przez co przypomina 9. |
| `digit-826cb4bf68f5` | 1 → 6 | Szeroka, rozlana podstawa pod pionową kreską przypomina dolną pętlę 6. |

Każda błędna para wystąpiła tylko raz, więc nie ma jednej najczęściej mylonej pary cyfr. Cyfra `9` pojawiła się jako błędna odpowiedź w 2 z 3 pomyłek testowych oraz w 3 z 4 pomyłek walidacyjnych ([results/validation_confusion_svm_rbf.csv](results/validation_confusion_svm_rbf.csv)), ale przy tak małej liczbie błędów jest to tylko luźna obserwacja, a opisy z tabeli to hipotezy oparte na podglądzie obrazów.

**Sprawdzenie odtwarzalności i działania CLI:** ponowne uruchomienie `train.py` i `evaluate.py` w czystej kopii kodu i danych (na tym samym środowisku `.venv`) wygenerowało identyczny model i pliki wyników. Skrypt `predict.py` po wczytaniu `models/model.joblib` w nowym procesie zwrócił dla wszystkich 200 obrazów testowych dokładnie te same cyfry co w `test_predictions.csv`, a brakujący plik i zły rozmiar obrazu odrzucił z komunikatem błędu.

## 4. Ocena przyjęcia prototypu i ograniczenia

**Przyjmuję rozwiązanie jako działający prototyp w ustalonym zakresie**, czyli do rozpoznawania pojedynczych, wstępnie wyciętych i wyśrodkowanych obrazów cyfr 8×8 pikseli z tego źródła danych, przy założeniu, że pojedyncze błędy są dopuszczalne lub wyłapywane w dalszej weryfikacji przez człowieka. Rozwiązanie spełnia wszystkie wymagania z zadania, działa lokalnie na CPU i bez ponownego uczenia po wczytaniu modelu.

**Ograniczenia**

* **Wrażliwość na przesunięcie znaku:** na moje polecenie agent sprawdził zachowanie zapisanego modelu na zbiorze walidacyjnym (`validation.csv`, bez ponownego dotykania `test.csv`). Przesunięcie obrazów o 1 piksel w prawo (uzupełnione zerami) obniżyło accuracy z 98,0% do **46,0%** (92/200, w tym 96 odpowiedzi „9”), natomiast osłabienie kontrastu o połowę (mnożenie pikseli przez 0,5) obniżyło wynik do **86,5%** (173/200). Wyniki zapisał skrypt [robustness.py](robustness.py) w [results/validation_robustness.csv](results/validation_robustness.csv). Po spłaszczeniu obrazu każda z 64 cech odpowiada konkretnej pozycji piksela, więc przesunięcie zmienia odległość euklidesową względem oryginału znacznie mocniej (mediana $\|x - x'\|^2 = 9{,}8$) niż osłabienie kontrastu ($3{,}8$). Warunkiem poprawnego działania jest więc identyczne wyśrodkowanie znaków jak w zbiorze uczącym.
* **Brak podziału autorów między treningiem a walidacją:** oba zbiory pochodzą z oryginalnego `optdigits.tra`, więc wynik walidacyjny mógł być zawyżony przez tych samych autorów pisma. Zbiór testowy pochodzi z osobnego `optdigits.tes` (od innych autorów) i utrzymał 98,5%, ale to wciąż tylko 200 obrazów z jednego historycznego źródła.
* **Ograniczony zakres wejścia i brak miary pewności:** nie sprawdzono innych skanerów ani zdjęć z telefonu, a model zawsze zwraca jedną z cyfr 0–9 i nie potrafi odrzucić nieczytelnego znaku.
* **Niesprawdzone:** odporność na szum, obroty i przesunięcia w innych kierunkach oraz działanie na innym systemie operacyjnym niż macOS.

**Pozostała praca przed rzeczywistym użyciem:** dodanie automatycznego centrowania znaków (lub treningu z augmentacją przesunięć i nową, niezależną oceną), wprowadzenie progu odrzucenia niepewnych odpowiedzi oraz sprawdzenie modelu na próbkach wyciętych z docelowych formularzy.