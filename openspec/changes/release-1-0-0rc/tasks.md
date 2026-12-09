# Tasks

## 1. Public API contract

- [x] 1.1 Inventory and document public imports, operations, settings, results, defaults and units; exercise representative documented examples against installed wheels.
- [x] 1.2 Document and test public exception behavior and backend limitations, including invalid inputs and native failures, on Linux and macOS.
- [ ] 1.3 Propose the public compatibility and deprecation policy for user review; check that it covers supported imports, models and behavior.

## 2. Distribution assurance

- [ ] 2.1 Verify clean installation and representative backend operations using the published wheels on each claimed platform; record Python, OS, architecture and artifact hashes.
- [ ] 2.2 Audit wheel and source-distribution native dependencies against pinned sources and applicable license notices; fix confirmed omissions and inspect the resulting archives.
- [ ] 2.3 Document the evidence-based support matrix and installation requirements; verify the installation commands and explicitly label untested platforms.

## 3. Release candidate

- [ ] 3.1 Prepare the RC version and release notes; validate OpenSpec, required checks and version consistency.
- [ ] 3.2 Publish the RC only after required CI passes; install and exercise the actual published artifacts on every claimed platform and record the results.
