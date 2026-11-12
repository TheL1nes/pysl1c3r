# Profile drukarek, materiałów i procesów

## Cel

Umożliwić wybór oraz konfigurację prawdziwych profili drukarek i materiałów dla OrcaSlicer, PrusaSlicer i Dragonfruit w kodzie, z zachowaniem pochodzenia parametrów i bez ukrytych przybliżeń.

## Wymagania

- Udostępnić jawne, typowane profile maszyny, dyszy, materiału i procesu, ich identyfikatory, wersje, pochodzenie oraz kompatybilność. Umożliwić odkrywanie dostępnych profili oraz odróżnianie profili upstream od użytkownika i własnych modyfikacji.
- Zachować dziedziczenie profili, ich rzeczywiste wartości domyślne i kolejność nadpisań na poziomie instancji i wywołania. Umożliwić odczyt efektywnej konfiguracji bez cięcia, w tym źródła wartości; nie mutować wejściowych ustawień.
- Uwzględnić pole robocze, dysze, limity ruchu, temperatury i charakterystyki materiałów FDM, a dla SLA m.in. wymiary obszaru, rozdzielczość, wysokość warstwy, ekspozycje, ruchy i gęstość. Nie wymyślać brakujących danych ani nie przenosić ustawień między drukarkami jako równoważnych bez potwierdzenia.
- Dostarczyć pełny profil Orca Prusa CORE One+ z właściwym wariantem dyszy oraz Prusament PLA; wariant MMU3 objąć [specyfikacją wielomateriałową](orca-multimaterial-multiplate.md). Zapewnić reprezentację profili SLA dla drukarek używanych w projekcie, w tym Photon Mono M7 Max i Sonic Mega 8K V2, na podstawie zweryfikowanych danych producentów.
- Dane profili i modele domenowe muszą być jawne i typowane; schematy generowane z kodu slicera poprawiać w generatorze. Użytkownik ma móc w pełni ustawić profil w kodzie bez konieczności ręcznego tworzenia plików JSON.
- Obsłużyć brak profilu, niezgodną dyszę, materiał lub wersję oraz częściowe dane przez precyzyjny wynik walidacji albo błąd. Dane podawane do wyceny i cięcia muszą być identyczne, o ile użytkownik jawnie ich nie zmieni.

## Kryteria odbioru

- Testy porównują efektywne wartości i dziedziczenie z profilem źródłowym odpowiedniej wersji, w tym CORE One+ i Prusament PLA. Sprawdzają również indywidualne nadpisanie, brak wymaganego pola i niezgodność wariantu.
- Te same ustawienia użyte w walidacji, wycenie i cięciu dają tę samą konfigurację. Wspierane profile SLA mają udokumentowane źródła i jednostki; czas oczekiwania nie jest utożsamiany z innym parametrem bez potwierdzenia.
- Obecne profile i istniejące API jednej drukarki i jednego materiału pozostają użyteczne; testy schematów i generatorów przechodzą.
