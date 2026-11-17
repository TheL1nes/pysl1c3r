# Rust crate notice fallbacks

Some published crates omit a license file despite declaring a license in Cargo metadata. These version-specific files come from the corresponding source revisions recorded in their published `.cargo_vcs_info.json`:

- `i_key_sort` 0.12.0: MIT license from [revision 688424e](https://github.com/iShape-Rust/iKeySort/blob/688424e09b7758d04e62e350160d164c7384f54b/LICENSE).
- `i_overlay` 9.1.0: MIT license from [revision 117637e](https://github.com/iShape-Rust/iOverlay/blob/117637e3a65804973da2bfd7c59f42773f4dcc0d/LICENSE-MIT), one of the licenses offered by the crate.
- `objc2-core-foundation` and `objc2-io-kit` 0.3.2: the license explanation from [objc2 revision 7b1abfd](https://github.com/madsmtm/objc2/blob/7b1abfd750a2cacaea71d6a56ecfb83cb7de560b/LICENSE.md), together with the Apache 2.0 text, one of the stated license options. The upstream explanation discusses the Apple SDK provenance of these generated bindings.

These fallbacks are specific to the stated versions from crates.io. A build fails if a crate has neither a packaged notice nor a matching fallback. Cargo metadata lists the target's dependency graph, including build dependencies; its presence in that list alone does not prove that a crate contributed code to the final binary.
