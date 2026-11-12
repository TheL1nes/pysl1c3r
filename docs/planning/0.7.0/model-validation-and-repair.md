# Walidacja modelu i naprawa przed drukiem

## Cel

Udostępnić sprawdzenie pliku zarówno pod kątem ogólnej drukowalności, jak i dopasowania do wskazanej konfiguracji drukarki, materiału i procesu — bez wykonywania `slice()` ani generowania G-code. Umożliwić naprawę wykrytych problemów i ponowną walidację wyniku.

Zakres kontroli geometrii obejmuje problemy opisane w [Thingport: Print quality checks](https://www.thingport.net/docs/features/print-quality/), z uwzględnieniem specyfiki FDM i SLA oraz rzeczywistych możliwości backendów.

## Stan obecny

Wspólny walidator sprawdza obecność plików, dozwolone rozszerzenia i minimalną objętość uzyskaną z informacji o modelu. To nie jest pełna walidacja geometrii, drukowalności ani zgodności z konfiguracją. Zakres obsługiwanych formatów zależy obecnie od slicera.

## Wymagania

### Ogólna walidacja pliku

- Sprawdzać poprawność odczytu i kompletność obsługiwanych plików STL, OBJ i 3MF, w tym brakujące zasoby lub części projektu. Dla formatów wspieranych przez dany backend, w tym STEP i buforów pozycji, jednoznacznie określić zakres dostępnych kontroli.
- Wykrywać pustą lub uszkodzoną geometrię, nieprawidłowe współrzędne, zerową objętość, zdegenerowane i zduplikowane ściany, otwarte krawędzie i dziury, krawędzie niemanifoldowe, niespójną orientację ścian oraz powierzchnie skierowane do wewnątrz.
- Identyfikować oddzielne bryły i luźne fragmenty, samoprzecięcia oraz podejrzaną skalę lub jednostki. Oddzielna bryła albo niewielki rozmiar nie są automatycznie błędem: mogą być zamierzone. Progi i istotność ustaleń muszą być jawne i możliwe do skonfigurowania.
- Zwracać informacje potrzebne do oceny problemu: rodzaj, ważność, liczbę lub lokalizację elementów, obiekt i — dla projektu wielopłytowego — płytę, jeśli można je ustalić. Udostępnić wymiary, jednostki, liczbę trójkątów i brył oraz objętość, gdy da się je wiarygodnie wyznaczyć.
- Rozróżniać wynik bez wykrytych problemów, wykryte problemy, błąd odczytu i kontrolę niewykonaną. Dla każdej niewykonanej kontroli podać przyczynę; nie traktować braku wyniku jako pozytywnej walidacji.

### Walidacja względem konfiguracji

- Przyjmować istniejące, konkretnie typowane ustawienia slicera, drukarki, materiałów i procesu oraz transformacje i pozycje z projektu lub konfiguracji. Nie zmieniać konfiguracji ani pliku podczas samej walidacji.
- Sprawdzić dopasowanie modelu i wszystkich jego instancji do rzeczywistego obszaru roboczego po uwzględnieniu jednostek, skali, orientacji i rozmieszczenia. Uwzględnić wysokość, geometrię stołu, obszary niedostępne oraz — gdy konfiguracja ich wymaga i można je obliczyć bez cięcia — marginesy podpór i elementów pomocniczych.
- Sprawdzić zgodność technologii FDM/SLA, formatów, dyszy lub rozdzielczości, wysokości warstwy, materiałów i parametrów procesu na podstawie danych dostępnych dla wybranego backendu. Dla projektu wielomateriałowego uwzględnić sloty, przypisania oraz obsługę MMU/AMS; dla wielopłytowego — ustawienia i wynik dla każdej wybranej płyty.
- Wykrywać, gdy parametry geometrii mogą wymagać podpór albo są mniejsze niż możliwości wybranej konfiguracji, o ile da się to uzasadnić dostępnymi danymi bez cięcia. Odsetek niepewności i zakres wykonanej analizy muszą być widoczne; nie deklarować gwarancji udanego wydruku.
- Oddzielać błędy blokujące od ostrzeżeń i informacji. Ustalenia dotyczące zgodności z konfiguracją mają wskazywać użyte ustawienia oraz element modelu lub płytę, których dotyczą. Nie sugerować zmiany skali, orientacji, materiału ani ustawień jako dokonanej operacji, jeśli faktycznie jej nie wykonano.

### Naprawa

- Umożliwić automatyczną naprawę obsługiwanych problemów oraz wybór konkretnych operacji, w tym naprawy siatki, orientacji ścian i usunięcia zdegenerowanych lub zduplikowanych elementów, jeśli backend je obsługuje. Zamknięcie dziur, usunięcie fragmentów i inne zmiany geometrii muszą być jawnie określone w ustawieniach naprawy.
- Zapisać wynik do wskazanego nowego pliku; wejście pozostaje bez zmian. Zachować jednostki, obiekty, instancje, transformacje, płyty i przypisania materiałów/kolorów w zakresie możliwym dla formatu wynikowego. Jeśli nie można zachować danych albo wykonać wybranej operacji, zgłosić to w wyniku lub odpowiednim wyjątkiem — bez cichej utraty informacji.
- Zwrócić typowany raport wykonanych, pominiętych i nieudanych operacji oraz zmian w geometrii i metadanych. Po naprawie ponownie uruchomić odpowiednie kontrole i zwrócić pozostałe problemy; zakończenie naprawy nie oznacza automatycznie poprawności modelu.
- Nie usuwać automatycznie drobnych elementów, nie łączyć osobnych brył i nie zmieniać skali ani orientacji bez wybrania odpowiedniej operacji. Nie zastępować brakujących części projektu zgadywaną geometrią.

### Integracja i wydajność

- Wykorzystać istniejące `BaseModelInfo`, `BaseModelValidator`, schematy i konwencje biblioteki. Zachować dotychczasowy przepływ walidatora podczas `slice()`; udostępnić walidację i naprawę także niezależnie od cięcia.
- Użyć jawnych modeli Pydantic i konkretnych typów dla ustawień, wyników, statusów i problemów. Zachować specyfikę formatów, slicerów i drukarek; nie ukrywać nieznanych informacji w nietypowanym wyniku.
- Wykonywać kontrole i naprawę bez GUI, CLI i podprocesów oraz bez generowania G-code. Mierzyć czas i szczytowy RAM na rzeczywistych modelach; dla zbyt dużego lub nieobsługiwanego przypadku zwrócić jawny wynik kontroli niewykonanej albo odpowiedni błąd.
- Wykorzystać informacje z [inspekcji 3MF](3mf-project-inspection.md) i zachować zgodność z wymaganiami [wielu materiałów i płyt Orca](orca-multimaterial-multiplate.md). Nie zakładać obsługi danej operacji tylko na podstawie obecności jej ustawienia w schemacie.

## Kryteria odbioru

- Rzeczywiste poprawne modele i kontrolowane przypadki z dziurą, krawędzią niemanifoldową, odwróconą powierzchnią, luźnym fragmentem, uszkodzonym plikiem i brakującą częścią 3MF dają właściwe, odróżnialne wyniki. Testy obejmują także brak możliwości wykonania kontroli.
- Ten sam model jest sprawdzany dla pasującej i niepasującej konfiguracji, w tym po transformacji; osobne przypadki obejmują ograniczenia XY i Z oraz różnice FDM/SLA. Walidacja nie wywołuje cięcia ani nie tworzy G-code.
- Projekty 3MF Bambu Studio i PrusaSlicer zachowują podczas kontroli podział na płyty, obiekty, kolory i przypisania materiałów. Błędy przypisań i nieobsługiwane konfiguracje MMU/AMS nie mogą dawać pozornego wyniku pozytywnego.
- Naprawa uszkodzonej siatki zapisuje nowy plik, raportuje zmiany i ponowną walidację. Test sprawdza też przypadek, którego naprawić się nie da, oraz projekt z danymi, których wybrany format wynikowy nie potrafi zachować.
- Regresje potwierdzają, że zamierzone drobne fragmenty i osobne bryły pozostają bez zmian, dopóki odpowiednia operacja nie została wybrana. Wyniki porównać z wiarygodnymi danymi referencyjnymi i zapisać zakres kontroli, czas oraz zużycie pamięci.
