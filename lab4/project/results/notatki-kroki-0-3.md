# Notatki z kroków 0–3

## Wyniki sprawdzeń, które zmieniły przebieg pracy

1. **Test `test_train_has_no_known_artifacts_and_no_empty_messages` nie przeszedł** (10 passed, 1 failed): w oczyszczonym tekście zostało `spamassassin taint org`.
   - Przyczyna: adres odbiorcy był usuwany przed zamianą URL i rozcinał link. Poprawiono kolejność i dodano test regresyjny.
   - Drugie trafienie (`zzzz` wewnątrz losowego ciągu znaków) było błędem oczekiwania testu; wzorzec zawężono do całego słowa.
   - Po poprawce: 12 passed.
2. **Przegląd `oof_errors.csv`**: nawet największe błędy mają prawdopodobieństwo około 0,5. Skłoniło to do porównania skali prawdopodobieństw dla różnych `C` (niżej).

## Decyzja o C (rozstrzygnięta: C=10)

PR-AUC jest praktycznie równe dla wszystkich C, więc pierwsza wersja kodu wybrała `C=0.1` na podstawie piątego miejsca po przecinku. Pomiary na tych samych podziałach OOF, wykonane przed decyzją:

| C | PR-AUC | zakres p | log-loss | Brier | próg | rozstęp progów | recall przy progu |
|---|---|---|---|---|---|---|---|
| 0,1 | 0,9951 | 0,461–0,551 | 0,649 | 0,228 | 0,496 | 0,006 | 0,973 |
| 1 | 0,9951 | 0,274–0,756 | 0,457 | 0,136 | 0,479 | 0,040 | 0,975 |
| 10 | 0,9951 | 0,061–0,955 | 0,221 | 0,047 | 0,450 | 0,121 | 0,972 |

Po decyzji dodano regułę do `cv.py` (remis w PR-AUC → najniższy log-loss) i powtórzono CV. Pliki w `results/` odpowiadają `C=10`.

## Pozostałe wyniki (stan przed zmianą C; aktualne w `summary.md`)

- Najlepszy PR-AUC: LogReg 0,9951, NB 0,9970, SVM 0,9955, reguły słownikowe 0,874, klasa większościowa 0,333.
- 95% CI różnicy względem LogReg: NB [-0,0048; 0,0111], SVM [-0,0002; 0,0015]. Obejmują zero, więc wygrywa LogReg.
- Diagnostyka 2×2: surowy tekst 0,977 / 0,974 (bez grup / z grupami), oczyszczony 0,995 / 0,995. Czyszczenie nie obniżyło wyniku; wariant surowy nie ma też tokenów zastępczych, więc różnicy nie można przypisać samym artefaktom.
- Błędy OOF nie skupiają się na wiadomościach obcojęzycznych (jedna w czołówce), więc nie dodano n-gramów znakowych.
- Po czyszczeniu: grupy duplikatów w train 3, 3, 2, 2, 2, 2; 5 wiadomości walidacyjnych podobnych do train.

## Odstępstwa i ograniczenia

- CV czyta `data/train.csv` i czyści tekst wewnątrz potoku (ta sama funkcja co dla `prepared/`), zamiast czytać `prepared/train.csv`.
- Próg to najniższy **zaobserwowany** wynik OOF spełniający limit FP.
- Bootstrap losuje całe grupy duplikatów.
- W teście „na sucho” limit 1 FP na 4 foldach (96 ham) jest luźniejszy niż 1/120; podano też wariant z limitem 0.
- Zostały ślady korpusu nieobjęte planem: `wrote` (37 ham, 0 spam) i `sep` (13 ham, 0 spam) z linii cytowania odpowiedzi.
- Reguły stopek obejmują tylko listy widziane w train.
- `validation.csv` został użyty tylko w przygotowaniu danych (suma, czyszczenie, szukanie duplikatów względem train). Nie policzono na nim żadnej metryki.
