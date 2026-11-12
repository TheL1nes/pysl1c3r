# Generowanie i ocena podpór FDM oraz SLA

## Cel

Zapewnić konfigurowalne podpory dla PrusaSlicer FDM/SLA, OrcaSlicer FDM i Dragonfruit SLA oraz spójność pomiędzy ich wyceną, wygenerowaną geometrią i plikiem druku.

## Wymagania

- Udostępnić jawne ustawienia generowania podpór właściwe dla technologii i backendu: włączenie lub wyłączenie, typ, obszar, odstępy i inne wspierane parametry. Nie przedstawiać ustawień jednego silnika jako równoważnych w innym bez weryfikacji.
- Uwzględniać podpory i ich ręcznie określone obszary zapisane w projektach 3MF, w zakresie obsługiwanym przez wybrany backend. Odróżnić zachowanie istniejących podpór od generowania nowych oraz blokad i wymuszeń podpór.
- Dla SLA analizować nowe wyspy i szukać punktów podparcia przy rzeczywistej wysokości warstwy. Kontrolować kontakt, kolizje z modelem i stołem oraz ograniczenia geometrii podpór; przypadek bez znalezionej trasy zgłaszać jednoznacznie. Nie zmieniać wymiarów podpór ani rozdzielczości w ukryciu.
- Pozwolić ocenić i obejrzeć wynik przed drukiem, w tym wyeksportować geometrię podpór tam, gdzie backend ją oferuje. Wskazać ograniczenia oceny: poprawny kontakt geometryczny nie gwarantuje wytrzymałości dla wybranej żywicy i drukarki.
- Wycena ma obejmować zużycie podpór i powiązanych elementów, a cięcie wykorzystywać te same ustawienia i tę samą interpretację geometrii. Wartości i ich zakres opisać zgodnie ze [specyfikacją wyceny](estimate-accuracy.md).
- Zachować obsługę wielu obiektów, części i płyt, z przypisaniem podpór do właściwego wyniku. Zapewnić zachowanie istniejących abstrakcji i natywną pracę bez CLI, GUI lub podprocesów.

## Kryteria odbioru

- Rzeczywiste modele i celowe przypadki regresyjne obejmują nawisy, małe i sąsiednie wyspy, cienkie części, ujemną i dodatnią pozycję Z, wiele brył, otwory, kolizje i duże pole druku. Sprawdzić warstwę 0,05 mm bez ukrytej zmiany ustawień.
- Potwierdzić kontakt i brak niezamierzonych kolizji wygenerowanych podpór oraz zgodność wyniku wyceny z geometrią i wynikiem `slice()`. Osobno sprawdzić formaty wyjściowe i poprawne zgłaszanie braku dostępnej trasy.
- Dla Prusy i Orcy porównać wyniki z odpowiednią wersją upstream przy tych samych profilach. Dla Dragonfruit porównać wartości z niezależnie sprawdzalnymi danymi referencyjnymi i zachować regresje rzeczywistych problemów, w tym Sappho.
- Zmierzyć czas i szczytowy RAM dla małych i złożonych modeli. Testy nie mogą uznawać zwrócenia liczby za dowód poprawnej geometrii podpór.
