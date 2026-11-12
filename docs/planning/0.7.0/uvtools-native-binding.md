# UVtools.Core przez binding pybind11

## Cel

Udostępnić wybrane funkcje `UVtools.Core` z Pythona przez binding pybind11 działający w tym samym procesie, bez uruchamiania UVtools CLI lub GUI. Integracja ma rozszerzać istniejącą bibliotekę `pysl1c3r` o pracę z gotowymi archiwami SLA, a nie zastępować slicery ani wprowadzać osobnej dystrybucji Python.

## Punkt wyjścia i ograniczenia

`UVtools.Core` jest biblioteką .NET, nie biblioteką C++. Sam pybind11 nie wywoła jej API bezpośrednio: potrzebna jest jawna granica między C++ a .NET. W pierwszej kolejności sprawdzić mały adapter C# eksportujący funkcje C i kompilację jako współdzieloną bibliotekę Native AOT; drugą możliwością jest hostowanie runtime .NET w tym samym procesie. Oba warianty wymagają sprawdzenia na rzeczywistych funkcjach i zależnościach UVTools przed wyborem. Zgodności z Native AOT ani rozmiaru wynikowego nie zakładać z góry.

## Wymagania

- Korzystać z `UVtools.Core` jako biblioteki, bez przepisywania UVTools i bez wywoływania `UVtoolsCmd`, aplikacji, podprocesów lub GUI. Binding C++ używa pybind11; operacje .NET działają w procesie wywołującego.
- Udostępnić odczyt właściwości archiwum SLA, czasu, ustawień, miniaturek i wybranych warstw; umożliwić konwersję formatów oraz analizę i naprawę problemów warstw, takich jak wyspy, pułapki żywicy lub puste warstwy, w zakresie potwierdzonym dla danej wersji `UVtools.Core`.
- Wskazywać dla każdego formatu i operacji rzeczywiste wsparcie odczytu, zapisu, konwersji i edycji. Osobno zweryfikować formaty potrzebne konkretnym drukarkom, w tym Photon Mono M7 Max i Sonic Mega 8K V2; sama nazwa rozszerzenia nie potwierdza zgodności z drukarką.
- Rozdzielić dane zapisane w archiwum od nowej wyceny slicera. Czas podawać w sekundach, a rozmiary i materiały z jawnymi jednostkami i źródłem. Nie przedstawiać braku informacji ani niewykonanej analizy jako poprawnego wyniku.
- Naprawy i konwersje zapisywać do wskazanego nowego pliku, nie zmieniając wejścia. Udostępnić typowany raport wykonanych, pominiętych i nieobsługiwanych operacji oraz ewentualnej utraty danych; nie zmieniać parametrów druku bez jawnego ustawienia.
- Dostosować integrację do istniejących abstrakcji i konwencji `pysl1c3r`: konkretne ustawienia i wyniki Pydantic, jawne sygnatury bindingów i precyzyjne wyjątki. Kod natywny i ewentualny adapter trzymać w `src/native`, binding przy właściwym wrapperze, schematy w pakiecie Python.
- Zbudować i przetestować wariant dla Linux x86_64 i macOS ARM64. Ustalić, które zależności runtime i natywne biblioteki obrazu są faktycznie potrzebne, w tym zależności EmguCV/OpenCV; zachować informacje o wersjach, źródłach i licencjach. Nie dołączać GUI ani całej aplikacji wyłącznie z wygody integracji.
- Zmierzyć przyrost rozmiaru wheel'a i bibliotek, czas startu, czas operacji i RAM dla Native AOT oraz — jeśli jest potrzebny — hostowanego .NET. Nie zakładać, że kompilacja AOT usunie wszystkie zależności albo będzie zgodna ze wszystkimi formatami.
- Zachować stabilne zwalnianie zasobów, bezpieczeństwo współbieżnych wywołań i odzyskiwanie po błędach. Anulowanie oraz limity zasobów opisać zgodnie ze [specyfikacją runtime](runtime-resources.md); nie obiecywać, że można bezpiecznie przerwać dowolną operację wewnątrz procesu.
- Uwzględnić istniejące funkcje Dragonfruit/Prusa SLA i [specyfikację podglądów](slicer-previews.md), unikając równoległych publicznych kontraktów dla tej samej operacji. Zwykła wycena i cięcie nie mogą wymagać inicjalizacji UVTools, jeśli go nie używają.

## Zadania

- [ ] Zweryfikować wersję `UVtools.Core`, wymagane formaty i zależności oraz przygotować minimalny adapter z jawnym interfejsem C.
- [ ] Sprawdzić Native AOT na Linux x86_64 i macOS ARM64: odczyt rzeczywistego archiwum, właściwości i warstwy; zapisać zgodność zależności, rozmiar, czas startu i RAM.
- [ ] Jeśli Native AOT nie obsługuje wymaganych funkcji, sprawdzić hostowanie .NET w tym samym procesie i wybrać wariant na podstawie wyników. Udokumentować ograniczenia i zależności.
- [ ] Zaimplementować binding pybind11 oraz typowane ustawienia, wyniki i błędy zgodnie z istniejącą strukturą biblioteki, bez CLI, GUI i podprocesów.
- [ ] Dodać odczyt właściwości, miniaturek i warstw oraz przetestowane operacje konwersji, analizy i naprawy archiwów SLA.
- [ ] Zintegrować biblioteki i licencje z buildem wheel'i dla Linuxa i macOS; sprawdzić instalację w czystym środowisku.
- [ ] Przetestować zgodność z UVTools na rzeczywistych plikach, sytuacje błędne, wielokrotne i współbieżne wywołania oraz zużycie zasobów.

## Kryteria odbioru

- Dla rzeczywistych archiwów SLA na Linuxie i macOS binding odczytuje właściwości, czas, miniatury i wybrane warstwy zgodnie z wynikami tej samej wersji UVTools. Testy potwierdzają zgodność zawartości i orientacji obrazów.
- Dla zweryfikowanych formatów testy obejmują konwersję oraz analizę i naprawę warstw, ponowny odczyt wyniku, zachowanie metadanych i oryginalnego pliku. Nieobsługiwany format, uszkodzone dane i nieudaną naprawę zgłaszać precyzyjnie.
- Testy potwierdzają działanie w tym samym procesie bez uruchamiania zewnętrznych programów oraz brak wymogu instalowania GUI. Sprawdzają powtarzane wywołania, równoległość zgodnie z kontraktem i odzyskiwanie po błędzie.
- Wynik zawiera pomiary rozmiaru, czasu startu i szczytowego RAM na obu platformach oraz dokumentuje ograniczenia AOT/runtime. Rozwiązanie uznaje się za gotowe dopiero po potwierdzeniu wymaganych formatów i zgodności bibliotek; test przykładowego API nie dowodzi wsparcia całego UVTools.
