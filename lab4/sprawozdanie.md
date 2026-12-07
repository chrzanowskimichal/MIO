MIO - lab 4 - Michał Chrzanowski

Github repo: https://github.com/chrzanowskimichal/MIO.git

Aplikacja agenta: Claude Code. Model: Claude Sonnet 5.5. Poziom rozumowania: medium

# Przegląd i odbiór prototypu klasyfikatora spamu

## 1. Cel i oceniany rezultat

Ocenianym rozwiązaniem jest lokalny demonstrator klasyfikatora spamu, który na podstawie tematu i treści wiadomości zwraca etykietę (`spam` lub `ham`), wyliczone prawdopodobieństwo `spam_probability`, próg decyzyjny oraz listę najważniejszych cech (`top_reasons`). Zakres projektu ogranicza się do historycznego korpusu SpamAssassin (180 wiadomości treningowych oraz 60 walidacyjnych), przy czym celem nie było osiągnięcie konkretnej skuteczności, lecz poprawne wdrożenie całego potoku zgodnie z wcześniejszymi ustaleniami.

Najważniejsze wymagania przyjęte do odbioru:

* ścisłe rozdzielenie uczenia i oceny (słownik TF-IDF oraz próg wyznaczane wyłącznie na zbiorze treningowym, grupy prawie-duplikatów nierozdzielane między foldy),
* możliwość wczytania zapisanego pliku modelu i wykonywania predykcji w nowym procesie bez ponownego uczenia,
* zgodność wygenerowanych predykcji z etykietami tych samych wiadomości na podstawie identyfikatora,
* pełna odtwarzalność przebiegu według instrukcji w `README.md`.

**Materiały źródłowe:** [plan z Labu 2](../lab3/plan-lab2.md) · [plan implementacji](../lab3/plan-implementacji.md) · [delegacja z Labu 3](../lab3/sprawozdanie.md) · [projekt oceniany (Lab 3)](../lab3/project/) · [projekt po poprawkach](project/)

## 2. Ustalenia code review

Ponieważ w Labie 3 nie było osobnego code review, zleciłem agentowi pełny przegląd implementacji przed wprowadzeniem jakichkolwiek zmian w plikach. Przegląd nie wykazał błędów podważających główne założenia na dostarczonym zbiorze danych, ale ujawnił cztery usterki techniczne w obsłudze przypadków brzegowych oraz kilka ograniczeń samego modelu.

**Potwierdzone błędy (poprawione w trakcie przeglądu)**

Po analizie ustaleń zleciłem agentowi usunięcie czterech wykrytych błędów implementacyjnych:

| Błąd | Skutek przed poprawką i podstawa wniosku | Stan po poprawce |
|---|---|---|
| Linia stopki ucinała całą dalszą treść wiadomości ([preprocess.py](../lab3/project/src/spamclf/preprocess.py)) | Spam umieszczony po linii przypominającej stopkę był klasyfikowany jako `ham` ($p = 0{,}28$) | Stopka jest odcinana tylko wtedy, gdy ma najwyżej 15 linii; taki spam daje `spam` ($p = 0{,}73$) |
| Pusta linia przed nagłówkiem lub zapis `subject:` zaburzały odczyt tematu | Zniekształcone cechy tematu dawały błędnie zawyżone prawdopodobieństwo ($p = 0{,}92$ zamiast $0{,}65$) | Spójne parsowanie niezależnie od wielkości liter i pustych linii ($p = 0{,}65$) |
| Pusta wiadomość w trybie wsadowym przerywała przetwarzanie całego pliku CSV ([predict.py](../lab3/project/src/spamclf/predict.py)) | Brak pliku wyjściowego przy jednym pustym rekordzie | Zapisywany jest wiersz z informacją w kolumnie `error`, a program kończy się kodem 1 |
| Zamiana adresów URL pochłaniała sąsiednie wykrzykniki | Ginął sygnał interpunkcyjny, który zgodnie z korektą K3 miał być zachowany | Wykrzyknik po adresie URL jest zachowywany jako osobny token |

Szczegółowe logi z weryfikacji znajdują się w plikach: [wyniki przed poprawką](review/wynik-przed-poprawka.txt), [wyniki po poprawce](review/wynik-po-poprawce.txt), [testy przed poprawką](review/testy-przed-poprawka.txt), [testy po poprawką](review/testy-po-poprawce.txt) oraz [opis poprawek](review/poprawki.md).

**Potwierdzone ograniczenia (pozostawione świadomie)**

* **Fałszywe alarmy poza korpusem:** na 6 ręcznie napisanych, neutralnych wiadomościach testowych model oznaczył 4 jako spam (np. zwykłe pytanie o fakturę dostało $p = 0{,}80$). Nie jest to próba losowa ani oszacowanie odsetka błędów, ale pokazuje, że bezbłędny wynik na zbiorze walidacyjnym nie przenosi się automatycznie na wiadomości spoza tego archiwum.
* **Częściowe obejście przez stopkę:** jeśli legalna treść jest oddzielona linią stopki od krótkiego spamu (do 15 linii), filtr nadal przepuszcza taką wiadomość jako `ham` ($p = 0{,}28$).

**Nierozstrzygnięte podejrzenia i ryzyka**

* Wśród cech o najwyższych wagach ([top_weights.csv](project/results/top_weights.csv)) znajdują się tokeny `__num__ __url__`, `subj_re` oraz `wrote`, które mogą rozpoznawać format historycznego archiwum list dyskusyjnych, a nie brak spamu.
* Zapisany plik `model.joblib` odwołuje się do kodu czyszczenia w projekcie, więc modyfikacja funkcji czyszczącej bez ponownego treningu zmieni przewidywania bez ostrzeżenia.

## 3. Zgodność z celem i dowody

| Wymagane zachowanie | Wynik sprawdzenia | Co potwierdza | Czego nie obejmuje |
|---|---|---|---|
| Rozdzielenie uczenia i oceny | [test_cv.py](project/tests/test_cv.py), [sumy zamrożenia](project/results/freeze_sha256.txt); w przeglądzie sprawdzono 50 foldów bez nakładania się wiadomości | Brak wycieku informacji w CV; model i próg ustalone przed oceną walidacyjną | Test słownika sprawdza pojedyncze wywołanie `fit`, test grup sprawdza 3 powtórzenia (15 foldów), a sprawdzenia 50 foldów nie zapisano jako pliku |
| Model działa bez ponownego uczenia | [test_model.py](project/tests/test_model.py) oraz [porównanie z zablokowanym `fit`](review/wynik-po-poprawce.txt) | Zapisany `model.joblib` odtwarza wszystkie 60 prawdopodobieństw z zerową różnicą | Test z Labu 3 zapisywał i wczytywał w nowym procesie tymczasowy model zamiast pliku docelowego |
| Zgodność predykcji z etykietami | [validation_predictions.csv](project/results/validation_predictions.csv) połączone z danymi po `message_id` | Pełna zgodność wierszy i etykiet ($TP = 20$, $TN = 40$) | Skuteczności na wiadomościach spoza dostarczonej paczki |
| Zgodność decyzji z progiem | `test_output_contract_and_threshold` | Etykieta `spam` przypisywana dokładnie wtedy, gdy $p \ge 0{,}450$ | Kalibracji samych wartości prawdopodobieństwa |
| Jakość na odłożonych danych | [validation_metrics.json](project/results/validation_metrics.json), [summary.md](project/results/summary.md) | PR-AUC równe 1,00 zarówno na pełnych 60 wiadomościach, jak i po usunięciu 5 prawie-duplikatów | Zdegenerowany przedział bootstrapowy $[1; 1]$ nie mierzy niepewności małej próby |
| Odtwarzalność przebiegów | Uruchomienie od zera w świeżym `.venv` (23 testy w Labie 3) oraz [porównanie po poprawkach](review/porownanie-z-lab3.txt) | Identyczne wyniki i pliki wyjściowe przy ponownym uruchomieniu na tym samym środowisku | Działania na innych systemach operacyjnych i wersjach Pythona |

**Kluczowy dowód: wynik 1,00 na zbiorze walidacyjnym a stabilność progu**

Na zbiorze walidacyjnym najsłabiej oceniona wiadomość spamowa uzyskała prawdopodobieństwo $p = 0{,}463$, natomiast najwyżej oceniona wiadomość legalna $p = 0{,}434$, przy progu ustalonym na $0{,}450$. Ten wynik pozwala przyjąć rozwiązanie jako prototyp na dostarczonym korpusie, ponieważ pokazuje, że cały potok (czyszczenie, wektoryzacja, model i próg wyznaczony wyłącznie na zbiorze treningowym) poprawnie rozdziela obie klasy na odłożonych danych. Nie dowodzi on jednak stabilności ani gotowości produkcyjnej: zapas względem progu wynosi tylko $0{,}016$ w dół (do $0{,}434$) i $0{,}013$ w górę (do $0{,}463$), więc przesunięcie progu do $0{,}430$ dałoby fałszywy alarm, a do $0{,}465$ przepuściłoby spam. Przy 60 wiadomościach przedział niepewności statystycznej jest również bardzo szeroki.

## 4. Decyzja

**Przyjmuję rozwiązanie w wersji po poprawkach ([project/](project/)) jako działający prototyp na dostarczonym korpusie danych.** Decyzja ta nie oznacza akceptacji modelu do filtrowania rzeczywistej poczty elektronicznej.

**Uzasadnienie decyzji**

* Wszystkie uzgodnione zachowania zostały potwierdzone wynikami sprawdzeń z tabeli powyżej.
* Cztery błędy wykryte podczas code review (limit 15 linii dla stopek, parsowanie tematu, obsługa pustych rekordów w CSV oraz zachowanie wykrzykników po URL) zostały usunięte i zweryfikowane — obecnie przechodzą wszystkie 33 testy.
* Ponowne uruchomienie pełnego potoku na poprawionym kodzie wygenerowało identyczne dane przetworzone, wagi modelu i metryki jak w Labie 3 ([porownanie-z-lab3.txt](review/porownanie-z-lab3.txt)).

**Uwagi dotyczące wprowadzonych poprawek**

* Poprawki wprowadzono po ocenie walidacyjnej, ale dotyczyły one wyłącznie przypadków brzegowych (limitu linii dla stopek, parsowania nagłówków, pustych wejść i kolejności tokenizacji URL) i nie zmieniły wag modelu, progu ani wyników na zbiorze walidacyjnym. Ponowne uruchomienie ewaluacji jest więc testem regresji, a nie ponownym strojeniem.
* Plik `freeze_sha256.txt` opisuje stan plików z momentu zamrożenia w Labie 3, dlatego sumy kontrolne zmodyfikowanych plików `preprocess.py`, `predict.py` i `cli.py` w `lab4/project/` różnią się od zapisu z Labu 3.
* Model i próg nie były korygowane pod kątem fałszywych alarmów z 6 ręcznych przykładów, ponieważ dopasowywanie parametrów po obejrzeniu wyników walidacji unieważniłoby jej wynik.

**Pozostające ograniczenia**

W przyjętym prototypie nadal występują ograniczenia: niewielki i jednorodny zbiór walidacyjny (przy 60 wiadomościach 95% przedział ufności dla czułości sięga w dół do ok. 0,83, a odsetek fałszywych alarmów w górę do ok. 0,09), wąski margines wokół progu decyzyjnego, fałszywe alarmy na przykładach spoza korpusu, częściowe omijanie filtra przez linię stopki oraz możliwe ślady historycznego korpusu w cechach. Nie sprawdzono również innej poczty niż z tego archiwum, kalibracji prawdopodobieństw, wydajności na dużych plikach ani innych systemów niż macOS. Przed ewentualnym użyciem na prawdziwej poczcie potrzebna byłaby osobna, nowa próba wiadomości do pomiaru fałszywych alarmów i ponownego doboru progu.