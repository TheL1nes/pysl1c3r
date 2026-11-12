# PrusaSlicer: wiele płyt

## Cel

Obsłużyć projekty PrusaSlicer z wieloma płytami w natywnym wrapperze, w tym wybór płyt, wycenę i cięcie z wynikiem dla każdej z nich. Utrzymać dotychczasowe wywołania dla jednej płyty.

## Stan obecny

Kod natywny korzysta z mechanizmów rozmieszczania PrusaSlicer i `MultipleBeds`, ale tworzy jeden obiekt `Print` i zwraca jeden wynik. Samo użycie tych mechanizmów nie potwierdza pełnej obsługi wielopłytowego projektu: zachowanie podziału, wyboru i wyników płyt wymaga osobnej weryfikacji na rzeczywistych projektach 3MF.

## Wymagania

- Odczytywać zapisane w projekcie płyty, obiekty, instancje, transformacje oraz dostępne ustawienia i materiały. Nie spłaszczać ich do jednego wydruku ani nie przenosić obiektów między płytami bez wskazanej operacji.
- Umożliwić wybranie jednej lub kilku płyt, a także przetworzenie wszystkich. Zachować identyfikator każdej płyty i przypisanie obiektów w całej ścieżce od odczytu do wyniku.
- Obsłużyć automatyczne rozmieszczenie na wielu płytach w zakresie wspieranym przez używaną wersję PrusaSlicer. Rozróżnić zachowanie dla istniejącego rozmieszczenia i świadomie zleconego ponownego rozmieszczenia.
- Dla `estimate()` zwracać wycenę osobno dla każdej płyty oraz łącznie; dla `slice()` zwracać odpowiadający płycie plik i wynik. Uwzględniać model, podpory i materiały zgodnie z danymi backendu; czasy podawać w sekundach.
- Wspierać osobne ścieżki FDM i SLA stosownie do rzeczywistych możliwości używanej wersji PrusaSlicer. Niewspierany format lub operację zgłaszać jednoznacznie, bez tworzenia pozornie poprawnego wyniku.
- Jednoznacznie obsługiwać puste i nieistniejące płyty, obiekty poza stołem, kolizje i częściowe niepowodzenia. Nie nadpisywać plików wyjściowych różnych płyt ani nie pomijać wyników bez informacji.
- Korzystać z istniejących abstrakcji i konkretnych modeli ustawień FDM i SLA. Nie łączyć backendów flagą technologii w publicznym API; wyniki płyt i sumy muszą być jawnie typowane.
- Zachować obliczenia natywne bez GUI, CLI i podprocesów. Wycena nie może wymagać eksportu plików druku.

## Kryteria odbioru

- Rzeczywisty projekt PrusaSlicer z co najmniej dwiema płytami zachowuje ich podział i rozmieszczenie; wycena wszystkich płyt oraz wybór jednej dają osobne, poprawnie przypisane wyniki.
- Wyniki poszczególnych płyt i sumy porównać z odpowiadającą wersją upstream PrusaSlicer dla identycznych ustawień. Testy obejmują eksport osobnych plików, puste lub nieistniejące płyty i brak dopasowania do stołu.
- Dla FDM oraz dla SLA w zakresie faktycznie obsługiwanym przez upstream sprawdzić osobno model, podpory, czasy oraz błędy. Niewspieranych przypadków nie oznaczać jako poprawne.
- Test regresyjny potwierdza zachowanie istniejącego API dla pojedynczej płyty oraz brak uruchamiania zewnętrznego procesu i eksportu podczas wyceny.

Odczyt projektów źródłowych i walidację opisują odpowiednio [inspekcja 3MF](3mf-project-inspection.md) oraz [walidacja i naprawa](model-validation-and-repair.md). Wymagania dla OrcaSlicer są w [osobnej specyfikacji](orca-multimaterial-multiplate.md).
