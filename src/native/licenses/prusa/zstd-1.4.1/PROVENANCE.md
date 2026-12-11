These files are from the Zstandard v1.4.1 source tree:
`https://github.com/facebook/zstd/tree/v1.4.1`. The pinned c-blosc tree contains
an `internal-complibs/zstd-1.4.1` directory without these license files; the
inspected static Blosc library includes Zstandard objects. All 82 files in
that directory match corresponding files under `lib/` in the v1.4.1 source
archive by checksum. The upstream archive also contains files not included in
the vendored directory. The inspected archive SHA-256 is
`f91ea3397e6cc65d398e1bc0713cf2f0b0de2fb85ea9dabb1eb3e8f1b22f8d6f`.
