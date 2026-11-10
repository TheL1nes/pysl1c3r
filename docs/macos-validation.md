# macOS: natywne budowanie i testy w GitLab CI

Zgłoszenie: [GitLab #5](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/work_items/5).

Cel: potwierdzić, że `slicer-engine` buduje się i działa natywnie na Macu, z zachowaniem publicznego API i obsługi STEP w Prusie oraz Orce. Pomiary fizycznych wydruków nie są kryterium odbioru wrappera. Regresje geometrii i podpór Dragonfruit pozostają częścią testów.

Apple Silicon (`arm64`) i Intel (`x86_64`) mają osobne wyniki. Na dostępnej maszynie sprawdzamy jej natywną architekturę. Drugą pozostawiamy jako niezweryfikowaną do czasu wykonania tych samych testów na odpowiednim Macu. Test na Apple Silicon uruchamiamy bez Rosetty.

## Runner i joby CI

2026-11-10: runner `ji3moh-maxi` (ID 1829) jest online, ma tag `macos`, platformę `darwin` i architekturę `arm64`. Joby są przypisane do tego tagu i dodatkowo sprawdzają system oraz architekturę. Homebrew i Xcode Command Line Tools muszą być dostępne dla użytkownika runnera.

Przygotowane joby:

1. `native-build-macos-arm64: [prusa]`, `[orca]`, `[dragonfruit]` — osobno budują backend i publikują jego archiwum w GitLab Package Registry. Job Dragonfruit uruchamia także testy Rust przed publikacją. macOS dyliby są pakowane przy danym backendzie, razem z bindingiem. Buildy mają wspólny `resource_group` i jeden proces kompilatora, aby nie uruchamiać kilku ciężkich kompilacji jednocześnie na jednym Macu.
2. `test-macos-arm64` — pobiera trzy archiwa dla Pythona 3.12 i tego macOS/ABI, składa wheel bez ponownej kompilacji i uruchamia istniejący zestaw testów oraz Pyright. Zachowuje wheel, sdist i raporty JUnit/coverage jako artefakty joba.

Buildy backendów uruchamia się ręcznie, kiedy brakuje archiwum dla danego klucza. `test-macos-arm64` uruchamia się automatycznie po zakończeniu uruchomionych buildów. Linuksowy test zależy od kontroli jakości i nie czeka na buildy Maca. Kolejne testy tego samego kodu natywnego korzystają z Registry; build backendu jest potrzebny po zmianie jego klucza. Samo utworzenie jobów nie potwierdza jeszcze działania wheela na Macu.

Publikacja macOS do Nexusa pozostaje wyłączona do uzyskania pozytywnego wyniku. Test macOS jest na razie nieblokujący. Intel pozostaje niezweryfikowany. Po odbiorze ARM64 można włączyć blokowanie pipeline przy błędach testu oraz publikowanie tej architektury.

## Uruchomienie lokalne do diagnostyki

Poniższe polecenia pozwalają odtworzyć build i testy poza runnerem.

### Kod i przygotowanie

Użyć checkoutu zawierającego bieżące zmiany do 0.6.1. Obecnie są lokalne na gałęzi `fix/0.6.1-native-runtime`, na bazie `373c2ec`; sam ten commit nie zawiera całego przygotowanego diffu. Przed testem trzeba przenieść również zmiany oraz nowy plik regresji `src/tests/test_data/models/Sapphos_Head_Refined.positions.bin.xz`. Nie przenosić linuksowych katalogów `build`, `.venv` i `.cache`.

Wymagane: Homebrew i Xcode Command Line Tools. Jeśli brakuje CLT, uruchomić `xcode-select --install` i zaczekać na zakończenie instalacji. Pozostałe zależności instaluje istniejący skrypt.

Polecenia Bash wykonywać z katalogu repo, w tej samej sesji:

```bash
set -euo pipefail
bash scripts/install_build_dependencies.sh all
uv python install 3.12
export UV_PYTHON=3.12
export SLICER_ENGINE_BACKEND=all
export CMAKE_BUILD_PARALLEL_LEVEL=1
export SLICER_ENGINE_BUILD_DIRECTORY="$PWD/build/native-macos-$(uname -m)"
unset SLICER_ENGINE_NATIVE_DIRECTORY

mkdir -p build/macos-validation
macos_artifacts="$(mktemp -d "$PWD/build/macos-validation/$(uname -m).XXXXXX")"
{
  sw_vers
  uname -m
  sysctl -n machdep.cpu.brand_string
  sysctl -n hw.memsize
  xcode-select -p
  xcrun clang --version
  cmake --version
  rustc --version
  uv --version
  git rev-parse HEAD
  git status --short
  "$(uv python find 3.12)" -c 'import platform, sys; print(sys.version); print(platform.machine())'
} > "$macos_artifacts/environment.log" 2>&1
git diff --binary > "$macos_artifacts/source.patch"
```

`source.patch` nie zawiera plików untracked. W zgłoszeniu wymienić także przeniesione nowe pliki; zbudowany wheel jest artefaktem dokładnie testowanego stanu kodu. Architektura Pythona musi odpowiadać `uname -m`.

### Build i istniejące testy

```bash
bash scripts/build_wheel.sh "$macos_artifacts/dist" \
  2>&1 | tee "$macos_artifacts/build.log"

bash scripts/run_local_tests.sh "$macos_artifacts"/dist/*.whl -n0 \
  2>&1 | tee "$macos_artifacts/tests.log"

PYO3_PYTHON="$(uv python find 3.12)" \
  cargo test --manifest-path src/native/dragonfruit/Cargo.toml \
    --target-dir "$macos_artifacts/rust-tests" --locked --lib --jobs 1 \
  2>&1 | tee "$macos_artifacts/rust-tests.log"

shasum -a 256 "$macos_artifacts"/dist/* > "$macos_artifacts/checksums.txt"
```

Skrypt testowy instaluje wheel w izolowanym środowisku i uruchamia testy poza źródłami pakietu. Obecny zestaw obejmuje wszystkie cztery klasy silników: `PrusaSlicer`, `PrusaSlicerSLA`, `OrcaSlicer`, `DragonfruitSlicer`; `info`, `estimate`, `slice`, eksport 3MF, preview SLA, błędy i odzyskanie działania po błędzie, współbieżne wywołania, nadpisywanie ustawień, STEP ze ścieżką Unicode w Prusie/Orce oraz regresje podpór Dragonfruit, w tym Sappho.

Oczekiwane na obecnym kodzie: 97 testów Pythona, 100% pokrycia kodu biblioteki, Pyright bez błędów i ostrzeżeń oraz 13 testów Rust. Każdą różnicę liczby testów lub pominięty test opisać zamiast usuwać test albo obniżać próg.

### Instalacja i zależności runtime

Sprawdzić osobną instalację zawierającą wyłącznie wheel i jego zależności runtime:

```bash
uv venv --python 3.12 "$macos_artifacts/runtime"
uv pip install --python "$macos_artifacts/runtime/bin/python" \
  "$macos_artifacts"/dist/*.whl

(
  cd "$macos_artifacts"
  env -u PYTHONPATH -u DYLD_LIBRARY_PATH -u DYLD_FALLBACK_LIBRARY_PATH \
    "$macos_artifacts/runtime/bin/python" - <<'PY'
import platform
from importlib.metadata import version

import slicer_engine
from slicer_engine import DragonfruitSlicer, OrcaSlicer, PrusaSlicer, PrusaSlicerSLA

print(version("slicer-engine"), platform.machine(), slicer_engine.__file__)
for engine_class in (PrusaSlicer, PrusaSlicerSLA, OrcaSlicer, DragonfruitSlicer):
    print(engine_class.__name__, type(engine_class()).__name__)
PY
) 2>&1 | tee "$macos_artifacts/runtime.log"

find "$macos_artifacts/runtime/lib/python3.12/site-packages/slicer_engine" \
  -type f \( -name '*.so' -o -name '*.dylib' \) \
  -exec file {} \; > "$macos_artifacts/binaries.log"
find "$macos_artifacts/runtime/lib/python3.12/site-packages/slicer_engine" \
  -type f \( -name '*.so' -o -name '*.dylib' \) \
  -exec otool -L {} \; > "$macos_artifacts/dependencies.log"
find "$macos_artifacts/runtime/lib/python3.12/site-packages/slicer_engine" \
  -type f \( -name '*.so' -o -name '*.dylib' \) \
  -exec otool -l {} \; > "$macos_artifacts/load-commands.log"
```

Sprawdzić architekturę wszystkich bibliotek oraz zależności i `LC_RPATH`: mają prowadzić do bibliotek zawartych w paczce albo bibliotek systemowych. Wykryte odwołania do Homebrew, SDK, checkoutu i katalogów budowania wymagają sprawdzenia; niedostarczona zależność z tych lokalizacji blokuje odbiór. Zapisać, czy host runtime miał Homebrew. Czysta venv na maszynie z Homebrew sama nie potwierdza niezależności bibliotek natywnych; potrzebna jest również kontrola zależności. Nie usuwać Homebrew w celu wykonania testu.

## Kryteria odbioru i wynik

- [ ] Natywny build kompletu backendów i wheel z poprawnym tagiem architektury oraz deployment targetem.
- [ ] Instalacja w osobnej venv i import wszystkich backendów poza źródłami repo.
- [ ] Pełny zestaw testów Pythona, 100% pokrycia i Pyright bez błędów/ostrzeżeń.
- [ ] STEP w Prusie FDM/SLA i Orce; podpory oraz regresja Sappho w Dragonfruit.
- [ ] Testy Rust przechodzą.
- [ ] Zależności dylib są dostarczone w paczce albo systemowe; brak zależności runtime od lokalnego środowiska budowania.
- [ ] Załączone wheel, sumy SHA-256 i logi. Większe artefakty można umieścić w GitLab Package Registry i podać link.
- [x] Runner macOS ARM64 jest online i dostępny dla projektu.
- [ ] Wynik oznaczony wyłącznie dla sprawdzonej architektury. Włączenie blokowania pipeline i publikacji macOS jest osobnym krokiem po pozytywnej pierwszej weryfikacji CI.

Wynik do zgłoszenia:

```text
Commit + lokalne zmiany / lista nowych plików:
Model Maca, CPU, RAM:
macOS / architektura Pythona:
Python / clang / Rust:
Wheel / SHA-256 / deployment target:
Python testy / pokrycie / Pyright:
Rust testy:
Runtime / sprawdzenie dylib / Homebrew na hoście:
Link do artefaktów i logów:
Apple Silicon: PASS / FAIL / NIE TESTOWANO
Intel: PASS / FAIL / NIE TESTOWANO
Problemy i kroki odtworzenia:
```
