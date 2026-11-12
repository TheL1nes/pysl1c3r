# Odczyt projektów 3MF: Bambu Studio i PrusaSlicer

## Cel

Udostępnić w `slicer-engine` narzędzia do odczytu informacji zapisanych w plikach 3MF z Bambu Studio i PrusaSlicer. Wynik ma pozwalać ustalić, co zawiera projekt, jakie materiały i kolory przypisano do modelu oraz dla jakiej drukarki przygotowano ustawienia.

Odczyt ma działać bez uruchamiania slicera, cięcia modelu i eksportu G-code. Bambu Studio i PrusaSlicer zapisują metadane własnych projektów w różny sposób; interpretację należy oprzeć na rzeczywistych formatach i wersjach tych aplikacji. Tam, gdzie inne slicery używają zgodnych metadanych, zachować możliwość ich obsługi bez utożsamiania wszystkich odmian 3MF.

## Wymagania

### Projekt i geometria

- Rozpoznać standardowy 3MF oraz — gdy metadane na to pozwalają — aplikację źródłową i wersję projektu. Brak rozpoznania producenta nie może uniemożliwiać odczytu danych zgodnych ze standardem.
- Udostępnić obiekty, części, instancje, ich nazwy i identyfikatory, jednostki, przekształcenia i wymiary. Przy wymiarach uwzględnić jednostki i transformacje instancji; nie modyfikować pliku wejściowego.
- Odczytać zapisany podział na płyty, ich identyfikatory, nazwy, przypisane instancje i pozycje, jeśli projekt je zawiera. Nie tworzyć fikcyjnego podziału na płyty na podstawie samego rozmieszczenia geometrii.
- Udostępnić zapisane w projekcie podglądy płyty lub modelu, gdy są dostępne, wraz z ich formatem i przypisaniem. Brak podglądu przedstawić jako brak danych.

### Kolory i materiały

- Odczytać kolory i materiały z właściwości standardowego 3MF oraz metadanych projektu danego slicera, jeśli są zapisane. Rozróżniać materiał, jego kolor i numer slotu; umożliwić identyfikację materiałów o tym samym kolorze i kolorów tego samego rodzaju materiału.
- Zachować przypisania do obiektów, części, instancji i — jeśli format je zawiera — poszczególnych obszarów lub ścian, w tym malowanie wielokolorowe. Nie sprowadzać modelu wielokolorowego do jednego koloru.
- Udostępnić dostępne nazwy profili, rodzaje i producentów filamentów, kolory, średnice, gęstości oraz inne jawnie zapisane dane potrzebne do wyceny. Sloty AMS/MMU identyfikować na podstawie metadanych projektu; nie sugerować, że fizycznie podłączone urządzenie ma taki sam stan.
- Rozróżniać kolory geometrii i tekstur od przypisania filamentu do druku. Gdy źródła podają sprzeczne wartości lub przypisania są niekompletne, ujawnić ten stan zamiast wybierać bez informacji albo dopisywać domyślne dane.

### Drukarka i ustawienia

- Odczytać zapisany model i wariant drukarki, profil maszyny, dyszę oraz inne dostępne parametry druku, materiałów i urządzenia wielomateriałowego. Rozróżnić nazwę lub profil zapisany w projekcie od potwierdzonej tożsamości fizycznej drukarki.
- Udostępnić zapisany slicer i profile procesu, maszyny oraz materiałów, a także przypisanie ustawień do płyt i obiektów tam, gdzie format je rozróżnia. Nie zakładać, że zapisany profil jest dostępny w lokalnej instalacji ani że jest zgodny z wybraną drukarką.
- Jeżeli projekt zawiera wyniki wcześniejszego cięcia, udostępnić dostępny szacowany czas i zużycie materiałów z oznaczeniem ich pochodzenia. Nie przedstawiać ich jako nowej wyceny. Czasy w wynikach podawać w sekundach.

### API i granice obsługi

- Zastosować istniejące konwencje i abstrakcje biblioteki oraz jawne, typowane modele Pydantic dla znanych danych projektu. Identyfikatory, kolory, jednostki, transformacje i przypisania mają mieć określone typy i ograniczenia. Nie zwracać surowych słowników zamiast modeli domenowych.
- Reprezentować dane nieobecne lub nierozpoznane jawnie; nie podstawiać zgadywanych kolorów, materiałów, drukarek ani wartości zużycia. Dane rozszerzeń o nieznanych polach można zachować wyłącznie jako transport, z jednoznacznym wskazaniem ich pochodzenia.
- Rozróżniać błędny lub niekompletny plik, nieobsługiwaną funkcję oraz brak opcjonalnych metadanych. Odczyt podstawowych danych nie może kończyć się błędem tylko dlatego, że projekt nie zawiera profilu drukarki albo podglądu.
- Odczytywać archiwum bez uruchamiania zewnętrznych programów i bez rozpakowywania go poza kontrolowany katalog. Ograniczyć zużycie pamięci przy dużych plikach i sprawdzać poprawność odwołań wewnątrz archiwum.
- Wynik odczytu ma nadawać się do wykorzystania w konfiguracji i wycenie wielomateriałowej oraz wielopłytowej opisanej w [specyfikacji OrcaSlicer](orca-multimaterial-multiplate.md), bez zakładania, że odczyt oznacza już obsługę cięcia takiego projektu.

Walidację do konfiguracji, ocenę drukowalności i naprawę opisuje [osobna specyfikacja](model-validation-and-repair.md). Generowanie i odczyt obrazów opisuje [specyfikacja podglądów](slicer-previews.md).

## Kryteria odbioru

- Rzeczywiste pliki 3MF z Bambu Studio i PrusaSlicer: odczytane obiekty, wymiary, drukarka, materiały i przypisania odpowiadają danym widocznym w aplikacjach źródłowych. Wersje aplikacji i oczekiwane wyniki są zapisane przy danych testowych.
- Projekt wielokolorowy obejmuje różne sloty, przypisanie części oraz malowanie powierzchni — o ile dany format je zapisuje. Test rozróżnia materiał od wizualnego koloru i sprawdza zachowanie przy brakujących metadanych.
- Projekt wielopłytowy zachowuje osobne identyfikatory i instancje płyt; dla projektów z zapisanymi podglądami test potwierdza ich przypisanie, format i odczyt.
- Testy obejmują standardowy 3MF bez metadanych producenta, inne jednostki, transformowane instancje, brak profilu lub podglądu, sprzeczne przypisania i uszkodzone odwołania w archiwum.
- Weryfikacja na dużym rzeczywistym projekcie obejmuje czas i szczytowe zużycie pamięci; odczyt nie uruchamia slicera i nie tworzy zmodyfikowanej kopii projektu.
