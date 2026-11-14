These files are from the Zstandard v1.4.1 source tree:
`https://github.com/facebook/zstd/tree/v1.4.1`. The pinned c-blosc tree contains
an `internal-complibs/zstd-1.4.1` directory without these license files; the
inspected static Blosc library includes Zstandard objects. Its vendored
`common/zstd_common.c` matches the v1.4.1 upstream file by SHA-256
`b39418b8a5091f3519af68d8cabdb75a72a0fcbb2ca5bd4b9523c3bcd3bdc376`.
This comparison does not establish that all vendored files are identical.
