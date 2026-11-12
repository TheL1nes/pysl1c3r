# Podglądy modeli, warstw i G-code

## Cel

Udostępnić generowanie oraz odczyt podglądów użytecznych w `slicer-engine`: miniaturek projektu lub modelu, obrazów plików i warstw druku oraz podglądu ścieżek G-code jako obrazu. Wynik ma być dostępny jako PNG do wyświetlenia lub zapisania do pliku.

## Stan obecny

Dragonfruit udostępnia `preview_layers()` dla zakresu warstw archiwum druku. Ustawienia jego zadania zawierają też pole miniatury. Nie oznacza to jeszcze, że wszystkie silniki generują miniatury modeli, obrazy G-code lub podglądy wszystkich formatów.

## Wymagania

### Miniatury i podgląd modelu

- Umożliwić wygenerowanie miniatury i obrazu modelu z plików wspieranych przez dany backend, w tym STL, OBJ, 3MF i STEP tam, gdzie format jest obsługiwany. Wskazać obiekt, instancję lub płytę, gdy plik zawiera ich więcej.
- Udostępnić zapisane w pliku miniatury i podglądy, a także umożliwić wygenerowanie nowego obrazu. Wynik musi określać, czy obraz pochodzi z pliku, czy został wygenerowany; brak zapisanej miniatury nie oznacza błędu geometrii.
- Uwzględniać jednostki, transformacje, pozycje oraz dostępne kolory i przypisania materiałów. Gdy projekt ich nie zawiera lub renderer ich nie obsługuje, zgłosić to w wyniku; nie przypisywać fikcyjnych kolorów materiałów.
- Pozwolić określić rozmiar obrazu, tło lub przezroczystość i widok kamery. Umożliwić uzyskanie zarówno małej miniatury, jak i większego obrazu PNG. Powtarzalne wejście i ustawienia powinny dawać porównywalny, powtarzalny kadr.
- Generowanie podglądu samej geometrii nie może wymagać cięcia modelu ani tworzenia G-code.

### Warstwy druku

- Rozwijać istniejący `preview_layers()` zgodnie z abstrakcjami biblioteki: umożliwić wybór pojedynczej warstwy i zakresu, z jednoznaczną numeracją oraz wynikiem przypisanym do warstwy i — jeśli dotyczy — płyty.
- Dla wspieranych archiwów SLA umożliwić odczyt zapisanych obrazów warstw jako PNG. Rozróżniać oryginalne dane warstwy od obrazu przeskalowanego lub przetworzonego; kontrolować rozdzielczość i interpretację orientacji.
- Wskazać obsługiwane formaty i ograniczenia poszczególnych backendów. Brak warstwy, błędny zakres i uszkodzone archiwum zgłaszać jednoznacznie. Nie wczytywać całego archiwum do pamięci, gdy wystarcza żądany zakres.

### Podgląd G-code

- Generować obraz PNG rzeczywistych ścieżek z istniejącego G-code oraz — jeśli backend to udostępnia — z wyniku cięcia. Udostępnić widok całego wydruku i wybranej warstwy lub zakresu warstw; obraz ma odpowiadać wskazanej płycie.
- Rozróżniać co najmniej ruch drukujący i przejazdy, a gdy dane na to pozwalają: materiały lub narzędzia, podpory, obrysy, wypełnienie i czyszczenie. Nie zgadywać roli ścieżki ani materiału, których nie można ustalić z pliku.
- Prawidłowo uwzględniać jednostki, tryby pozycji i ekstruzji, zmiany narzędzia oraz ruchy i łuki obsługiwane przez parser. Nieznane lub nieobsługiwane instrukcje zgłaszać w wyniku; nie przedstawiać niepełnej interpretacji jako kompletnego podglądu.
- Pozwolić wybrać widok z góry lub przestrzenny oraz rozmiar obrazu. W wyniku podać zakres warstw, płytę i ewentualne ograniczenia interpretacji, tak aby nie pomylić obrazu G-code z podglądem samej geometrii.
- Jeżeli G-code lub 3MF zawiera zapisaną miniaturę, umożliwić jej odczyt oddzielnie od generowania nowego podglądu. Nie zakładać, że osadzony obraz odpowiada aktualnej geometrii lub wszystkim warstwom.

### API i wykonanie

- Wykorzystać istniejące komponenty i abstrakcje silników oraz jawne modele Pydantic dla ustawień i metadanych wyników. Określić format danych obrazu, wymiary, źródło i jednostki oraz typowane błędy; nie zwracać nietypowanych struktur w miejsce znanego kontraktu.
- Udostępnić obraz jako dane PNG oraz możliwość zapisu do wskazanego pliku bez nadpisywania źródła. Obsłużyć zarówno pojedynczy obraz, jak i wiele obrazów z jednoznacznym powiązaniem do warstw i płyt.
- Zachować istniejące działanie `preview_layers()` Dragonfruit i weryfikować możliwości każdego silnika osobno. Nie deklarować funkcji jako obsługiwanej, dopóki odpowiedni backend i format nie zostały przetestowane.
- Pracować lokalnie bez GUI, CLI i podprocesów, również w środowisku bez ekranu, na wspieranych platformach Linux i macOS. Zachować lekki runtime; zmierzyć czas i szczytowy RAM dla rzeczywistych modeli i G-code.
- Powiązać archiwa SLA z [bindingiem UVtools.Core](uvtools-native-binding.md), a odczyt zapisanych podglądów i informacji o płytach z [inspekcją 3MF](3mf-project-inspection.md), a wycenę i wynik osobnych płyt z wymaganiami [OrcaSlicer](orca-multimaterial-multiplate.md) i [PrusaSlicer](prusaslicer-multiplate.md).

## Kryteria odbioru

- Rzeczywiste pliki modeli i projektów z `test_data`, w tym 3MF z kolorami, transformacjami i wieloma płytami, dają poprawne PNG o żądanych wymiarach. Testy sprawdzają przypisanie do płyty, zachowanie proporcji, tło oraz wykrywanie zapisanej miniatury.
- Dla archiwum SLA wybrana warstwa i zakres warstw odpowiadają danym źródłowym. Testy obejmują nieprawidłowy zakres, uszkodzony plik i porównanie wymiarów oraz orientacji obrazu.
- G-code z różnymi warstwami, przejazdami, ekstruzją, zmianą narzędzia i obsługiwanymi łukami daje obraz zgodny ze ścieżkami źródłowymi. Testy pokrywają różne tryby pozycji i ekstruzji oraz przypadek nieobsługiwanej instrukcji.
- Osadzony podgląd można odczytać bez cięcia, a wygenerowanie miniatury modelu nie zapisuje G-code. Podgląd G-code na obrazie pokazuje faktyczne ścieżki, nie tylko geometrię modelu.
- Na Linuxie i macOS testy potwierdzają działanie bez ekranu i podprocesów oraz brak zmian pliku źródłowego. Dla dużego rzeczywistego modelu i G-code zapisane są czas oraz szczytowe zużycie pamięci.
