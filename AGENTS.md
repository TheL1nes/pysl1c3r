# Zasady pracy nad slicer-engine

- Dostosowuj rozwiązanie do istniejącej biblioteki. Wykorzystuj jej abstrakcje, schematy i konwencje. Nie przepisuj `core`, `engines` ani publicznego API dla wygody nowej implementacji.
- Zachowuj istniejące interfejsy i przepływ `BaseSlicer.slice → _before_slice → _slice` z walidatorem. Zmiana backendu nie uzasadnia usuwania tych kontraktów ani ich parametrów generycznych.
- Wrapper deleguje do komponentów `slicer`, `model_info` i `project_exporter`, zgodnie z pierwotną strukturą projektu. Korzystaj z `BaseSlicer`, `BaseModelInfo` i `BaseProjectExporter`; nie przenoś implementacji wszystkich operacji do wrappera.
- Zachowuj podział Prusy na `common`, `fdm` i `sla`. FDM i SLA mają osobne klasy i konkretne typy ustawień; nie łącz ich klasą sterowaną flagą `technology` ani dziedziczeniem SLA po FDM.
- Konfiguracja i wyniki mają być jawne i type-safe. Używaj konkretnych modeli Pydantic z nazwanymi polami, właściwymi typami, ograniczeniami i enumami. `settings: dict[str, str]`, `dict[str, Any]`, `Any`, `object` i `JsonValue` nie zastępują znanego schematu domenowego.
- Zachowuj konkretny typ ustawień i wyniku danego slicera w całej ścieżce publicznego wywołania. Nie ukrywaj go w ogólnym `BaseModel`, nieparametryzowanym generyku ani `ModuleType`.
- Surowe JSON, tekst i słowniki są dopuszczalne wyłącznie jako format transportowy lub rzeczywiste mapy o zmiennych kluczach. Waliduj je na granicy integracji; nie zwracaj ich zamiast znanych modeli konfiguracji i wyników.
- Bindingi C++/Rust mają jawne sygnatury typów. Walidacja modelu i deklaracje typów muszą odpowiadać rzeczywistemu zachowaniu bindingu. Nie maskuj braków typowania przez `cast`, `type: ignore`, wyłączanie kontroli lub dynamiczne tworzenie modeli.
- Korzystaj z istniejących `BaseSlicerSchema`, `BaseSliceSettings` i `BaseSlicerResult`, gdy odpowiadają roli modelu. Nie twórz równoległych zamienników ani dodatkowych wrapperów, takich jak pośrednia klasa `Slicer`.
- Schematy generowane z kodu slicerów poprawiaj w generatorze i regeneruj. Nie dodawaj ręcznych wyjątków do wygenerowanych plików.
- Każdy nowy lub zmieniany moduł określa `__all__`. Komentarze mają wyjaśniać istotne ograniczenia lub decyzje; nie opisywać oczywistej implementacji.
- Importy Pythona umieszczaj wyłącznie na poziomie modułu. Zakaz importów lokalnych w funkcjach, metodach i klasach; cykle zależności rozwiązuj przez właściwy podział modułów.
- Nowe własne moduły, funkcje i atrybuty nazywaj bez początkowego `_`. Zachowuj wymagane nazwy protokołów Pythona i metod nadpisywanych z istniejących abstrakcji.
- Usuwaj nieużywane elementy starej integracji razem z importami i zależnościami, w tym modele pobierania wydań i pozostałości AppImage.
- Zachowuj jeden pakiet `slicer-engine` i układ `src/slicer_engine`, `src/native`, `src/tests`, `scripts` obok `src`. Nie twórz osobnych dystrybucji dla backendów.
- Źródła C++ i Rust trzymaj w `src/native`, bindingi `.so` i `.pyi` przy wrapperach w `src/slicer_engine/engines/<slicer>`, modele w `src/slicer_engine/schemas`. Nie twórz `src/slicer_engine/native`.
- Zmiany pozostawiaj bez commita i push, dopóki użytkownik ich nie zleci.
