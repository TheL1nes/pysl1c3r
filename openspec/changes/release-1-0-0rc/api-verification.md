# API examples: 0.7.1

The API overview's estimate example was exercised with the published 0.7.1
wheels and the same CaliCat STL (SHA-256
`48421dffc0db3d843b4810c211bfca7baa44abcc074857a3718e9c589bb3fc0b`).
All four engines returned positive material and time estimates on Linux x86_64
and macOS arm64. The Dragonfruit settings and JSON Schema example also passed
on both systems. Python was 3.12.14 on Linux and 3.12.16 on macOS.

The wheels were downloaded from Nexus. Their SHA-256 values were
`5d34e847be6145ecbb3df1a7f0568bc29876e202f168c9df4dfa1c1ef8b86a98`
for Linux and
`4a917a5f03c12b7a180b4ac5bc2fbde93be651923c1248ba105877c8ec9d1f26`
for macOS. The macOS wheel was transferred to the test host and its hash
verified there. These examples do not exercise every API operation or prove
identical estimates across platforms.

For the exception documentation, each published 0.7.1 wheel was exercised on
its platform with an invalid STL and a missing STL. All four engines raised
`ModelReadError` with a native cause and `FileNotFoundError`, respectively.
Dragonfruit rejected zero layer height with Pydantic `ValidationError` and an
oversized CaliCat with `BuildPlateExceededError`. Existing integration tests
also cover recovery after invalid input, support collisions, output failures,
invalid archives and plate errors. These checks cover selected failure paths,
not every possible native exception.
