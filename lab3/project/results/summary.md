# Podsumowanie

## Model

Regresja logistyczna, `C=10`, próg 0,450, TF-IDF 1–2-gramy (7086 cech), uczenie na 180 wiadomościach.

## Wyniki

**Out-of-fold (train, 5 foldów × 10 powtórzeń), PR-AUC:** LogReg 0,9951; NB 0,9970; SVM 0,9955; reguły słownikowe 0,874; klasa większościowa 0,333. Różnice NB i SVM względem LogReg są nieistotne. Przy progu: średnio 1 FP na 120 ham, recall 0,972.

**Walidacja (jedna ocena po zamrożeniu, `freeze_sha256.txt`):**

| Zbiór | n (spam) | PR-AUC | Precision | Recall | FP | FN |
|---|---|---|---|---|---|---|
| pełny | 60 (20) | 1,000 | 1,000 | 1,000 | 0 | 0 |
| bez prawie-duplikatów | 55 (15) | 1,000 | 1,000 | 1,000 | 0 | 0 |

## Jak czytać wynik walidacji

- **To nie jest dowód bezbłędności.** Przedział bootstrapowy PR-AUC [1; 1] jest zdegenerowany: przy pełnym rozdzieleniu próbkowanie nie pokazuje niepewności. Dwustronny 95% przedział dokładny (Cloppera-Pearsona) dopuszcza dla pełnego zbioru recall od około 0,83 i odsetek FP do około 0,088.
- **Margines wokół progu jest bardzo mały:** najsłabiej oceniony spam ma p=0,463, najwyżej oceniony ham p=0,434, próg to 0,450.
- **Zbiór jest łatwy i jednorodny** (walidacja z tych samych archiwów co train). Wynik nie mówi o skuteczności na innej lub współczesnej poczcie.

## Odstępstwa od planu

- `C` wybrano regułą dodaną po obejrzeniu wyników treningowych (uzgodnioną przed treningiem końcowym): przy remisie w PR-AUC najniższy log-loss. Pierwotny kod wybrałby `C=0.1`, z prawdopodobieństwami ściśniętymi w 0,46–0,55. `C=10` to skraj siatki.
- CV czyta `data/train.csv` i czyści tekst wewnątrz potoku zamiast czytać `prepared/train.csv`.
- Próg to najniższy zaobserwowany wynik OOF spełniający limit FP; bootstrap w CV losuje grupy duplikatów.
- SVM porównano tylko na PR-AUC (bez prawdopodobieństw).

## Ograniczenia

- Model wciąż korzysta z możliwych śladów korpusu: `__num__ __url__` (najsilniejsza cecha ham, prawdopodobnie odnośniki typu `[1] http://…` w newsletterach), `subj_re`, `wrote`. Nie usunięto ich, żeby nie stroić czyszczenia po obejrzeniu wag.
- Dużą wagę mają słowa funkcyjne (`you`, `your`, `the`, `it`), co może oznaczać różnicę stylu źródeł, a nie spamu.
- Małe litery gubią sygnał wielkich liter; reguły stopek obejmują tylko listy z train; nie ma obsługi załączników, MIME ani innych języków.
- Próg dobrano przy proporcji 1:2 spam do ham, która nie odpowiada prawdziwej skrzynce. Kalibracji nie sprawdzono osobno.
- W teście progu „na sucho” (4 foldy → 5.) wyszło średnio 1,2 FP, czyli nieco powyżej limitu 1.
- Diagnostyka 2×2: surowy tekst 0,992 / 0,991, oczyszczony 0,995 / 0,995 (bez grup / z grupami). Różnice są małe i nie rozdzielają wpływu artefaktów od tokenów zastępczych.

## Nie sprawdzono

- Innych wersji Pythona niż 3.13 ani innego systemu niż macOS.
- Odporności na celowe omijanie filtra, wydajności na dużych plikach.
- Sum `raw_sha256` i `body_sha256` z manifestu (brak surowych archiwów).
