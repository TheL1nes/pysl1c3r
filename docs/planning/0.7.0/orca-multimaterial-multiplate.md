# OrcaSlicer: wiele materiałów i wiele płyt

## Cel

Umożliwić konfigurację wydruku wielomateriałowego oraz obsługę projektów OrcaSlicer zawierających wiele płyt przez natywny wrapper `slicer-engine`. Konfiguracja, wycena i wynik cięcia mają zachowywać informacje o materiałach i płytach.

## Stan obecny

- Poprzedni wrapper CLI zwracał wynik cięcia osobno dla każdej płyty. Obecny wrapper natywny tworzy jeden obiekt `Print` i zwraca jeden wynik; obsługa wielu płyt projektu 3MF nie została zweryfikowana.
- Schematy Orca zawierają listę filamentów oraz ustawienia związane m.in. z kolorami, czyszczeniem i wieżą czyszczącą. Samo istnienie tych pól nie potwierdza prawidłowego przekazania całej konfiguracji wielomateriałowej do `libslic3r`.
- Dostępne profile nie zawierają pełnego profilu Prusa CORE One+ z MMU3. Przykład oparty na MK4S HF z wybranymi nadpisaniami jest przybliżeniem do wyceny.

Odczyt informacji z projektów źródłowych opisuje [specyfikacja inspekcji 3MF](3mf-project-inspection.md).

## Wymagania

### Materiały i MMU/AMS

- Udostępnić jawne, typowane ustawienia wielu filamentów: profil i parametry każdego materiału, kolejność slotów oraz przypisanie materiału do obiektu lub części modelu. Zachować obsługę przypisań zapisanych w projekcie 3MF.
- Przekazywać konfiguracje materiałów do Orca tak, aby ustawienia jednego filamentu nie zastępowały pozostałych. Umożliwić nadpisanie ustawień wybranego filamentu bez zmiany innych.
- Obsłużyć ustawienia zmiany materiału, objętości czyszczenia oraz wieży czyszczącej, gdy są włączone. Używać rzeczywistych możliwości backendu i profilu drukarki; nie zakładać zamienności Bambu AMS i Prusa MMU3.
- Dodać kompletny profil Orca dla Prusa CORE One+ z MMU3 i Prusament PLA na podstawie właściwego profilu źródłowego. Zachować informacje o pochodzeniu i wersji profilu; nie przedstawiać profilu MK4S jako pełnego profilu CORE One+.
- Zwracać zużycie i szacowany czas z uwzględnieniem zmian materiału i czyszczenia. Udostępniać zużycie osobno dla każdego materiału oraz łącznie; rozróżniać zużycie modelu, podpór i czyszczenia, jeśli backend dostarcza te dane. Nie zastępować nieznanych wartości zerem.
- Walidować liczbę slotów, przypisania i zgodność ustawień. Nieobsługiwaną konfigurację zgłaszać jednoznacznym wyjątkiem, zamiast jej pomijać lub zwracać pozornie poprawną wycenę.

### Wiele płyt

- Wczytywać projekt 3MF wraz z podziałem na płyty, obiektami, instancjami, pozycjami i przypisaniami materiałów. Umożliwić wskazanie płyty albo przetworzenie wszystkich płyt.
- Przy automatycznym rozmieszczaniu umożliwić rozmieszczenie obiektów na wielu płytach zgodnie z ustawieniami Orca. Zachować istniejącą możliwość pracy na jednej płycie.
- Zwracać osobny typowany wynik dla każdej przetworzonej płyty: identyfikator, wynik wyceny i — dla `slice()` — odpowiadający jej plik. Dostępne mają być również łączne zużycie i czas. Czasy podawać w sekundach.
- Pusta, nieistniejąca lub nieobsługiwana płyta nie może zostać pominięta bez informacji dla wywołującego. Częściowe niepowodzenie musi jednoznacznie wskazać płytę i przyczynę.

### Integracja

- Dostosować rozwiązanie do istniejących abstrakcji `BaseSlicer`, walidatora, komponentów wrappera i jawnych modeli Pydantic. Zachować typy konkretnych slicerów oraz przepływ `slice → _before_slice → _slice`.
- Schematy generowane z kodu slicera zmieniać w generatorze i regenerować. Utrzymać działające wywołania dla jednego materiału i jednej płyty.
- Nie wymagać uruchomienia GUI, CLI ani zewnętrznego procesu. `estimate()` nie może wymagać eksportu G-code.

## Kryteria odbioru

- Jednomateriałowy model na jednej płycie nadal daje prawidłowy wynik `estimate()` i `slice()`.
- Projekt z co najmniej dwoma różnymi materiałami zachowuje ich ustawienia i przypisania; wynik zawiera zużycie każdego materiału, sumę oraz rzeczywiste zużycie czyszczenia i czas zmian, gdy występują.
- Projekt 3MF z co najmniej dwiema płytami daje osobny wynik i plik dla każdej wybranej płyty; sumy zgadzają się z wynikami płyt. Test obejmuje także wybór jednej płyty i nieprawidłowy identyfikator.
- Rzeczywiste wyniki porównać z odpowiadającym im profilem i wynikiem upstream OrcaSlicer, przy identycznych modelach i ustawieniach. Rozbieżności oraz dokładność porównania opisać w testach lub ich danych.
- Sprawdzić osobno błędne przypisanie slotu, niezgodny profil oraz konfigurację nieobsługiwaną przez backend. Przypadki te muszą kończyć się wskazującym przyczynę błędem.
