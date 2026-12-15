# Assemble the Shiori Ren’Py iPhone companion

On Ubuntu with Python 3.9 or newer, Git and curl, run this command in the directory containing assemble.py and template.tar.xz.

```sh
python3 assemble.py --output dist
```

The script writes dist/Shiori-RenPy-iOS-Device.tar.xz. Use a dedicated output directory. A successful run replaces an existing file of that name. The script needs access to public HTTPS endpoints on GitHub, renpy.org and files.pythonhosted.org. It requires no account, signing keys or Apple tools.

The template holds the SHA-256 manifest, original text files, notices, instructions, Shiori scripts, provenance records and the executable file list from the verified device bundle. To inspect the input list, use `tar -xJOf template.tar.xz UPSTREAM.tsv`. The two full SDK entries record provenance for app runtime data and are omitted from this download. Both source tarballs, both pygame_sdl2 releases, both renios ZIPs and three Python source releases are checked against the pinned SHA-256 values.

The per-version BUILD-INPUTS.tsv files identify selected objects from [renpy-build](https://github.com/renpy/renpy-build). The script fetches those exact Git blobs and verifies Git object IDs and SHA-256 hashes. For a local offline check, pass `--cache DIRECTORY` one or more times with the nine downloaded files and a bare source.git containing those objects. MetalANGLE’s arm64 slice is copied into a single-architecture universal header. The script copies only device library inputs into the result.

The script verifies all 1,774 files and checks the complete decompressed tar stream against the reference digest. This covers contents, file names, modes, timestamps and member order. XZ compression may vary by liblzma version. Use the SHA-256 printed at the end of the run for the compressed release file.

| Reference | SHA-256 |
| --- | --- |
| SHA256SUMS | `57fc276626cfecb8033972f6cc412601029ba158fe9c8a4ee96800d66a986168` |
| Decompressed tar | `1547845627cf9a534e08132935f8ba6c1face9a71d41e4f930c6dcd399fc4ce8` |
| Locally checked tar.xz | `66107a4cb553dc6a9a400b9e8dd0b014defdc280c4101864fb53243369493938` |

The device companion includes separate instructions for relinking both runtime frameworks with Xcode and for adding simulator support in a full Shiori checkout. Its bundled Shiori source files retain their Mozilla Public License 2.0 terms. See LICENSE in the template and the notices under App/Resources/Acknowledgements for other components.
