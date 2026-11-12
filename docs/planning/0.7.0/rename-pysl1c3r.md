# Zmiana nazwy projektu na pysl1c3r

## Cel

Zmienić nazwę projektu i dystrybucji Python z `slicer-engine` na `pysl1c3r`, a przestrzeń importów z `slicer_engine` na `pysl1c3r`. Zmiana obejmuje istniejący pakiet i wszystkie trzy backendy, bez dzielenia ich na osobne dystrybucje.

## Wymagania

- Zmienić nazwę pakietu w metadanych projektu, zależnościach, lockfile, wheelu i pakiecie źródłowym. Zapewnić instalację przez `pip` i `uv` pod nazwą `pysl1c3r` oraz importy `pysl1c3r`.
- Przenieść pakiet Python do `src/pysl1c3r`, dostosować wewnętrzne importy, typy, pliki `.pyi`, zasoby i ścieżki bindingów. Zachować układ `src/native`, `src/tests` i `scripts` oraz istniejący podział backendów i abstrakcje biblioteki.
- Dostosować CMake, skrypty budowania, generatory, testy, konfigurację narzędzi, dokumentację i przykłady. Zmiana nazwy nie może zmieniać działania slicerów, ustawień, wyników ani jednostek.
- Sprawdzić nazwy modułów i symbole inicjalizacji bindingów C++/Rust, ścieżki bibliotek współdzielonych i licencji oraz dostęp do zasobów po instalacji. Zaktualizować generatory schematów zamiast ręcznie poprawiać pliki generowane.
- Dostosować CI, klucze i ścieżki artefaktów natywnych oraz publikację do Nexus/GitLab Registry. Nie dopuścić do przypadkowego użycia artefaktu z niezgodną strukturą pakietu; zachować możliwość niezależnego budowania backendów.
- Zaktualizować nazwę i odwołania do repozytorium w dokumentacji i konfiguracji integracji, jeśli repozytorium również zostanie przemianowane. Uwzględnić skutki dla istniejących zależności i adresów.
- Przygotować opis migracji: stara i nowa nazwa instalacji, importy, zmiany w zależnościach oraz wpływ na istniejące wdrożenia. Jawnie ustalić i udokumentować ewentualny okres zgodności starej nazwy; nie dodawać równoległej implementacji bibliotek.
- Zachować oznaczenia autorstwa i licencje. Zaktualizować instrukcje projektu, w tym `AGENTS.md`, tak aby wskazywały nową nazwę i strukturę po migracji.

## Kryteria odbioru

- Czysta instalacja wheel'a i pakietu źródłowego pod nazwą `pysl1c3r` umożliwia import, odczyt informacji, wycenę i cięcie przez Prusa FDM/SLA, Orca oraz Dragonfruit.
- Testy typowania, generowania schematów i istniejące testy regresyjne przechodzą po zmianie importów. Wyniki dla tych samych danych i ustawień nie zmieniają się wskutek samej zmiany nazwy.
- Wheel'e Linux x86_64 i macOS ARM64 zawierają właściwe bindingi, biblioteki i licencje; pakiety oraz artefakty natywne można odtworzyć i pobrać z docelowych rejestrów.
- Instrukcja migracji i przykłady działają w czystym środowisku. Wersja pierwszego wydania pod nową nazwą oraz ewentualna zgodność starej nazwy są świadomie ustalone przed publikacją.
