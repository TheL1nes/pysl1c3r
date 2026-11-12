# Aktualizacja silników slicerów

## Cel

Podnieść wersje natywnie używanych OrcaSlicer, PrusaSlicer i Dragonfruit do aktualnych stabilnych, zgodnych wersji źródłowych oraz sprawdzić wpływ zmian na API, schematy, wyniki i dystrybucję `slicer-engine`.

## Wymagania

- Dla każdego z trzech projektów ustalić i zapisać dotychczasową oraz docelową wersję i dokładną rewizję źródeł. Przed aktualizacją zweryfikować oficjalne wydanie, zgodność zależności, wspierane platformy i istotne zmiany upstream. Jeżeli najnowsze wydanie nie nadaje się do integracji, podać konkretną przyczynę i wybraną wersję.
- Aktualizować silniki niezależnie, tak aby można było zbudować, przetestować i ocenić każdy backend osobno. Utrzymać jeden pakiet `slicer-engine` i istniejące abstrakcje, konkretne typy ustawień, wyników i ścieżki FDM/SLA.
- Dopasować istniejące patche, integrację bibliotek natywnych i bindingi do nowych źródeł. Usunąć patche, które przestały być potrzebne, po potwierdzeniu równoważnego działania upstream; nie maskować brakujących funkcji lub niezgodności.
- Zaktualizować generatory zgodnie z kodem właściwych wersji slicerów i ponownie wygenerować schematy. Sprawdzić typy, wartości domyślne, ograniczenia i enumy; nie poprawiać wygenerowanych plików ręcznie ani nie zastępować znanych pól nietypowanymi danymi.
- Zweryfikować profile maszyn, materiałów i procesów oraz ich zgodność z nowymi wersjami. Dla CORE One+ i MMU3 uwzględnić [wymagania wielomateriałowe](orca-multimaterial-multiplate.md); profil musi pochodzić z właściwych źródeł, a nie z nieoznaczonego przybliżenia innej drukarki.
- Zachować powtarzalność buildów: przypięte rewizje, zależności, odpowiednie informacje o licencjach oraz prawidłową identyfikację artefaktów każdego backendu. Zmiana jednego backendu nie powinna wymagać niepotrzebnej przebudowy pozostałych.
- Budować i weryfikować natywne biblioteki oraz pakiety dla Linux x86_64 i macOS ARM64 na wspieranych systemach. Nie wprowadzać zależności od GUI, CLI ani AppImage do wykonywania operacji w bibliotece. Zachować wsparcie STEP tam, gdzie jest obecnie dostępne.
- Udokumentować świadome zmiany zachowania i zgodności publicznego API, wpływ na istniejące projekty oraz ewentualne ograniczenia nowego backendu. Wyceny i wyniki porównywać przy identycznych profilach i ustawieniach, z czasami w sekundach.

## Kryteria odbioru

- Każdy backend buduje się z przypiętych źródeł, a wygenerowane schematy odpowiadają właściwej wersji; testy generatorów, typowania i istniejących kontraktów przechodzą.
- Prusa FDM, Prusa SLA, Orca FDM i Dragonfruit przechodzą testy informacji o modelu, wyceny, cięcia, eksportu oraz regresji właściwych dla danego silnika. Obsługa błędnych plików i nieobsługiwanych opcji pozostaje jawna.
- Wyceny i pliki wyjściowe dla rzeczywistych modeli z `test_data` porównano z odpowiednią wersją upstream dla tych samych ustawień. Osobno sprawdzono podpory, materiały, czas, formaty i STEP tam, gdzie są obsługiwane; odchylenia mają uzasadnione tolerancje.
- Zmierzono czas i szczytowy RAM na tych samych modelach przed aktualizacją i po niej oraz rozmiar paczek. Udokumentowano istotne regresje; nie deklaruje się poprawy bez pomiaru.
- Test instalacji zbudowanych wheel'i na Linuxie i macOS potwierdza ładowanie bibliotek i pracę bez kompilatora. Artefakty w rejestrze odpowiadają przypiętym źródłom i platformie.
