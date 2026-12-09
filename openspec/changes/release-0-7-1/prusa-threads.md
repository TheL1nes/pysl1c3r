# Prusa thread limits

On the published 0.7.0 macOS 27 arm64 wheel (SHA-256
`e2a5fd4c662ffb68351214559429b0d9061e5f5b7b88c1f1b09a0c2becb494e9`),
the first Prusa job fixes a process-wide TBB limit at its requested thread
count. A subsequent request for more threads remains constrained. This affects
both FDM and SLA because they initialize the same scheduler.

With the same CaliCat warm-up and Frances SLA estimate, starting the process
with one thread followed by a request for eight produced a TBB warning, used
one measured CPU thread and took 6.483 seconds. Starting with eight followed
by eight used eight measured CPU threads and took 2.426 seconds. These are
single runs on the same Mac, not a benchmark guarantee. The unpatched wheel
failed all four SLA/FDM ordering cases in the new subprocess regression.

The pinned Prusa source calls `enforce_thread_count` from the first print's
thread-pool initialization. Its function-static TBB control persists after
that print. The wrapper already executes each job in its own TBB task arena;
an initial diagnostic removed the permanent control. A locally
relinked macOS module with that change used eight measured CPU threads after a
one-thread first job and took 1.936 seconds for the same second estimate. All
four ordering cases passed with that module. This module used the cached build
and dependencies on the Mac; it is not a clean build or a release artifact.

The warning-based regression passes on the unpatched Linux wheel, where the
same warning was not observed, so it does not independently prove the Linux
fix. A complete native rebuild and installed-wheel tests on both platforms are
still required. The initial local Linux test invocation accidentally imported
the source tree without native bindings; rerunning from outside that tree
resolved that setup failure.
A targeted run of the existing Prusa integration cases against the same
locally relinked macOS module also passed: 22 passed, 43 deselected. It does
not replace the full installed-wheel test suite.
Eight further CaliCat exports with the relinked module, changing the requested
thread count from one up to eight and back, returned the same layer-content
hash and support volume; the prior measurement confirms that this module can
use eight CPU threads after a one-thread job.
With `LC_ALL=pl_PL.UTF-8`, a CaliCat FDM export following an SLA estimate had
4,729 identical G0–G3 lines whether the first job requested one or eight
threads (SHA-256 `468408be70582491ae710b41befa507df4032ef5199c35d1d670b836197bebb0`).
The only comma in these lines occurred in a G-code comment. The four targeted
ordering cases also passed under this locale. These checks cover one locale and
model, not all locale-dependent paths.
At the pinned Orca revision, the corresponding thread-pool initializer does
not call `enforce_thread_count`; the Prusa patch follows that existing backend
behavior while retaining the wrapper's per-job task arena.

The current regression was also run on macOS with the same model fixture in
all four FDM/SLA orderings. All four failed against the unmodified Prusa thread
limit in the CI wheel from job 25881 and passed with the locally relinked
thread-limit candidate. The isolated test directory emitted an unknown-marker
warning because it did not include the repository pytest configuration.

On the published Linux x86_64 wheel (SHA-256
`92a8f37e5110fa217d4cc2e95d89b0b440fc4b71aa766fa84ac865230dd41393`),
reading the bundled TBB library's active global control in a diagnostic process
showed a limit of 16 before slicing, 1 after an FDM estimate requesting one
thread, and still 1 after a subsequent estimate requesting four. The tested
Prusa and TBB binaries were checked against the wheel. This directly confirms
the persistent limit on Linux; the diagnostic uses a private TBB symbol and is
not a portable public API test.

A separate Linux subprocess test exposed an additional initialization hang in
the published wheel: when another native library limits the shared TBB global
control to one worker, an FDM estimate requesting four threads did not finish
within 20 seconds. The same 10 mm box finished in under one second when the
requested limit was one, or when no external TBB limit was present. A small
external C++ diagnostic set the global control, and the wheel's own TBB library
reported an active limit of one. This is a separate failure from the persistent
limit. On macOS, a locally relinked diagnostic module with only the persistent
limit removed also timed out after 10 seconds under an external limit of one.
A second module that additionally caps initialization by the active TBB limit
completed the same four-thread request and returned `1.6076398460581154` g.
Its four existing FDM/SLA ordering regressions also passed. The external-limit
hook was diagnostic only; the candidate still needs installed-wheel tests on
both platforms and a portable regression for this hang. That initial variant
was not tested with changes to the global limit during initialization.

A further macOS diagnostic forced the external TBB limit from four to one
between reading the active limit and entering Prusa's initialization loop.
The candidate still timed out after eight seconds. The diagnostic module used
a synchronization hook and a one-second pause to make this ordering repeatable;
the hook is not part of the production patch. Reading the limit once is not a
complete fix for concurrent limit changes. A later diagnostic removed the
initialization calls from the print path and used Prusa's existing TBB locale
observer for the job. A numeric locale guard restored the caller's locale.
This variant completed the forced ordering above, passed the four FDM/SLA
ordering cases, and preserved the caller's Polish decimal separator. A CaliCat
G-code comparison under the same locale matched the earlier diagnostic after
both one-thread and eight-thread warm-ups. These are local macOS checks; the
patch still needs installed-wheel tests on both platforms and a portable hang
regression.
A subprocess regression checks that a Prusa estimate preserves the caller's
`C.UTF-8` character encoding. It failed with the observer alone and passed with
the numeric locale guard on the macOS diagnostic module.
A wider targeted run against the guarded macOS diagnostic passed 26 Prusa
integration cases; 43 other cases were deselected and the isolated directory
reported its unregistered native-test marker. Under Polish locale the guarded
variant also produced the same 4,729 movement lines after one- and eight-thread
warm-ups, with commas occurring only in a G-code comment.

A second local macOS module compiled the current patched `Print.cpp`,
`SLAPrint.cpp` and wrapper runtime against the cached native build. It passed
26 Prusa integration cases and completed an FDM estimate requesting four
threads while an external TBB control limited parallelism to one. The external
control was exposed through a test-only hook; it is not part of the production
module. This was not a clean installed-wheel build, and the isolated test
directory again reported its unregistered marker.

## CI artifact follow-up

The Linux Prusa native archive published by job 25926 (SHA-256
`576dc40872c07a97c8c74786ec91ce0eed74a051d741efa3f79761cac620bb65`)
was assembled with an existing candidate package. With an external TBB limit
of one, a four-thread box estimate completed and returned 1.607639846 g. In
a separate process, the bundled TBB library reported a global limit of 16
before and after estimates requesting one and four threads. The earlier
published wheel hung in the external-limit case and retained a limit of one.
The diagnostic uses a native helper and a private TBB symbol, not public API.

The five new thread-order and locale regression cases passed with that Linux
archive, but also passed with the previous Linux candidate. They therefore do
not independently detect the Linux defect. A portable automated regression for
the external-limit case remains outstanding.

A Linux regression now builds a small helper against the wheel's bundled TBB
library and sets a public `global_control` limit of one before requesting four
threads from both Prusa FDM and SLA. It verifies the limit before and after each
estimate. Both estimates completed with the patched Linux native archive; the
published 0.7.0 Linux wheel timed out separately in both cases. The regression
is skipped on macOS, where the wheel links TBB statically. The macOS diagnostic
above remains evidence for that platform, not an installed-wheel regression.
Pipeline 4906 subsequently passed the installed-wheel suite on both systems,
including the Linux external-limit regression and the macOS thread-order
regression. It still did not test an external limit on the macOS wheel.

In one Linux process, 600 estimates alternated between Prusa FDM and SLA and
requested one or four threads. After each of 200 intentionally malformed STL
inputs, a valid estimate succeeded. RSS sampled after completed jobs was
103.4 MiB after the first and 123.3, 124.8, 125.7, 128.6 and 130.1 MiB after
120, 240, 360, 480 and 600 jobs; the highest sample was 131.2 MiB. The run
took 265.07 seconds.

The same workload completed on macOS 27 arm64 using the wheel from job 25932
(SHA-256 `78add05862dc8902a839add16ca929d33a3c0a9d3ed47e8e4ac2ff6b16a1b40f`);
the loaded Prusa module matched that wheel. RSS was 97.3 MiB after the first
job and 191.3, 192.6, 192.8, 193.0 and 195.2 MiB after the same intervals.
The run took 136.99 seconds. These are sampled RSS values for one small model
and one process per platform, not peak memory or proof of indefinite stability.
Ten alternating FDM/SLA estimates also preserved the caller's character
encoding and decimal separator while switching between `C` and `pl_PL.UTF-8`
on macOS, and between `C` and `en_US.UTF-8` on Linux.
