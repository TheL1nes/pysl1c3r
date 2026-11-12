# Normalizacja projektów 3MF

## Cel

Umożliwić zapis znormalizowanej kopii projektu 3MF dla wybranego slicera docelowego. Pierwszym przypadkiem jest projekt MakerWorld/Bambu Studio otwierany w PrusaSlicer; architektura ma pozwalać dodawać kolejne udokumentowane kombinacje.

[Thingport: Normalized MakerWorld 3MFs](https://www.thingport.net/docs/features/normalized-3mf/) opisuje problem utraty części, kolorów, płyt i ustawień podczas otwierania projektu Bambu w innych slicerach. Jest to punkt odniesienia dla funkcji, a nie założenie, że wszystkie formaty i ustawienia są wzajemnie równoważne.

## Wymagania

- Przyjmować plik źródłowy oraz jawnie wskazany format i slicer docelowy. Zapisywać nowy plik pod wskazaną ścieżką; nie zmieniać oryginału. Odczyt projektu wykorzystywać zgodnie ze [specyfikacją inspekcji 3MF](3mf-project-inspection.md).
- Zachowywać geometrię, jednostki, obiekty, instancje, transformacje i płyty oraz prawidłowe pozycje względem stołu. Nie scalać płyt, obiektów ani brył tylko dla uproszczenia konwersji.
- Przenosić kolory filamentów, przypisania materiałów do części i zapisane malowanie powierzchni w formie rozumianej przez docelowy slicer, w zakresie jego rzeczywistych możliwości. Rozróżniać wizualny kolor modelu od przypisania materiału do druku.
- Przenosić nazwy i parametry profili oraz ustawienia projektu, płyt i obiektów tam, gdzie istnieje udokumentowane równoważne znaczenie. Nie przypisywać fizycznej drukarki, nie wymyślać parametrów i nie udawać równoważności ustawień różnych silników.
- Zachowywać podglądy i metadane tam, gdzie są poprawne w formacie docelowym. Raportować zachowane, przekształcone, nieobsługiwane i utracone dane, w szczególności ustawienia, materiały, kolory, malowanie, płyty i zasoby. Jeżeli konwersja nie jest możliwa, zwrócić precyzyjny błąd i nie tworzyć pliku udającego poprawny wynik.
- Udostępnić jawne ustawienia konwersji i typowany wynik z informacją o pliku, źródle, celu i zmianach. Obsługiwać nieznane rozszerzenia jako dane źródłowe tylko wtedy, gdy ich zachowanie w pliku docelowym nie prowadzi do mylącej interpretacji.
- Wykonywać konwersję lokalnie, bez GUI, CLI i podprocesów oraz bez cięcia i generowania G-code. Zachować rozsądną kontrolę pamięci i poprawność odwołań wewnątrz archiwum.
- Powiązać konwersję z [walidacją i naprawą](model-validation-and-repair.md): umożliwić sprawdzenie wyniku bez automatycznej, niezgłoszonej naprawy geometrii. Nie traktować poprawnej struktury archiwum jako dowodu poprawnego wydruku.

## Kryteria odbioru

- Rzeczywiste projekty MakerWorld/Bambu obejmujące wiele płyt, części, instancji, materiałów i malowane powierzchnie są konwertowane do PrusaSlicer. Wynik otwiera się w docelowej wersji i zachowuje obsługiwane elementy oraz ich pozycje i przypisania; wyniki porównać z aplikacjami źródłową i docelową.
- Testować także standardowy 3MF, brak opcjonalnych metadanych, niestandardowe jednostki, transformacje, brakujący zasób oraz ustawienie, którego nie można przenieść. Raport musi wskazać rzeczywiste ograniczenia bez cichej utraty danych.
- Plik wejściowy pozostaje identyczny. Testy sprawdzają wynik walidacji, wielkość pliku, czas i szczytowy RAM na dużym projekcie, a także brak uruchomienia slicera i generowania plików druku.
- Dla kolejnych slicerów docelowych dodać osobne dane referencyjne i testy zgodności. Obsługę konkretnej kombinacji deklarować dopiero po weryfikacji, a nie na podstawie samego wspólnego rozszerzenia `.3mf`.
