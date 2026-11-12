# Zasoby, równoległość i działanie ciągłe

## Cel

Zapewnić przewidywalne zużycie CPU i RAM oraz poprawne działanie biblioteki przy wielu kolejnych i równoległych zadaniach w aplikacjach korzystających z `pysl1c3r`.

## Wymagania

- Zmierzyć zimny start, kolejne zadania, czas CPU i ścienny, bieżący oraz szczytowy RAM dla każdego backendu na Linuxie i macOS. Uwzględnić zróżnicowane rzeczywiste modele, wiele płyt, podpory oraz naprzemienne małe i duże zadania.
- Jawnie określić działanie ustawienia liczby wątków, współbieżność wywołań, blokady globalne i zwalnianie pamięci. Weryfikować, czy kolejne zadania nie zachowują niezamierzonych danych ani nie powodują nieograniczonego wzrostu RAM.
- Określić mechanizm limitów czasu i pamięci oraz anulowania dla zadań natywnych. Obecnego anulowania wątku Pythona nie przedstawiać jako zatrzymania obliczeń natywnych. Jeżeli do twardego przerwania konieczny jest proces zarządzany przez aplikację, opisać ten kontrakt bez wprowadzania podprocesu do zwykłego wywołania biblioteki.
- Po błędzie, anulowaniu lub przekroczeniu limitu raportować precyzyjny status i dostępność częściowych wyników; nie pozostawiać uszkodzonych plików, blokad ani pozornie kompletnej wyceny. Kolejne zadania muszą pozostać możliwe do wykonania.
- Zweryfikować zachowanie wielu instancji i wywołań współbieżnych dla wszystkich backendów. Ograniczenia upstream i serializację jasno udokumentować, zamiast obiecywać równoległość niezgodną z rzeczywistym działaniem.

## Kryteria odbioru

- Zautomatyzowany pomiar obejmuje co najmniej 30 kolejnych zadań dla każdego backendu oraz równoległe wywołania. Raport oddziela pierwszy start od kolejnych przebiegów, błędy od sukcesów oraz RAM chwilowy od szczytowego.
- Testy obejmują nieprawidłowe wejście pomiędzy poprawnymi zadaniami, odzyskiwanie po błędach oraz anulowanie i limity zgodnie z rzeczywistym kontraktem wykonania.
- Wyniki przed zmianami i po zmianach porównano na tych samych modelach, ustawieniach, platformach i ograniczeniach CPU. Żadnej poprawy wydajności nie deklaruje się bez pomiaru.
