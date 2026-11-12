# Dokładność i rozliczenie wyceny

## Cel

Zapewnić, aby wycena materiału i czasu odpowiadała temu, co dany slicer faktycznie przygotowuje do druku, oraz pozwalała rozliczyć składniki i poszczególne materiały.

## Wymagania

- Zwracać całkowite zużycie materiału i czas oraz zużycie modelu, podpór i innych składników dostępnych w backendzie. Rozróżniać m.in. purge, wieżę, brim, skirt i pad, jeśli źródło pozwala na ich identyfikację; niewiadomych danych nie zastępować zerem.
- Dla wielu materiałów i płyt udostępnić wyniki każdego materiału i każdej płyty oraz sumy. Jednoznacznie określić, co wchodzi do sum, jak liczone są nakładające się role i w jaki sposób dane są przypisane do profilu i slotu.
- Przekazywać rzeczywiste gęstości i ustawienia użytych materiałów, a dla SLA ekspozycje, warstwy dolne, czasy oczekiwania i ruch. Ujawnić ograniczenia modelu czasu i rozróżnić parametry o różnej semantyce, np. light-off i oczekiwanie przed ekspozycją.
- Podawać czasy i czas obliczenia jako liczby sekund, bez utraty dostępnej precyzji. Wynik ma zawierać wystarczające dane do ustalenia użytego slicera, wersji i efektywnej konfiguracji.
- `estimate()` nie zapisuje G-code ani archiwum; wynik ma odpowiadać `slice()` przy identycznych danych wejściowych i efektywnych ustawieniach, w granicach udokumentowanej dokładności. Nie zastępować pełnego obliczenia przez nieoznaczone przybliżenie z objętości.

## Kryteria odbioru

- Dla rzeczywistych modeli z `test_data` porównać wycenę z wyjściowym G-code lub archiwum oraz z odpowiednim upstream slicerem, przy jednakowej konfiguracji. Zapisać tolerancje i uzasadnić różnice precyzji.
- Osobno sprawdzić FDM, SLA, podpory włączone i wyłączone, wiele materiałów, purge oraz wiele płyt w zakresie obsługiwanym przez backend. Sumy muszą odpowiadać właściwym składnikom, bez podwójnego liczenia.
- Testy obejmują różne gęstości, czasy ekspozycji i ruchu, ułamkowe sekundy, brak danych oraz nieprawidłową konfigurację. Wycena nie tworzy pliku druku ani nie uruchamia podprocesu.
