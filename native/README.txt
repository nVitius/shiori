Native sources for the Shiori AltStore Classic preview

Download the Shiori source linked from this same GitHub release. Its LICENSE
covers Shiori. Acknowledgements lists third-party notices. REVISIONS.txt and
Package.resolved identify the engine inputs for this build. Use the source
tree on an Apple Silicon Mac. See Scripts/altstore/README.md for the tools.

Keep a Git checkout of the released revision. Run Scripts/altstore/prepare.sh
in that checkout to fetch the native components, apply the published patches,
and build the stock iOS frameworks. Scripts/altstore/build.sh then packages
the player. Use the accompanying Ren'Py materials for the Ren'Py runtimes.

This archive includes FFmpeg n8.0.3 as compiled from source for Shiori,
all seven Swift packages and the engine build scripts and patches.
To relink with a modified FFmpeg, make your changes to Vendor/ffmpeg after
fetching, then run Scripts/ffmpeg/build-ios-ffmpeg.sh, rebuild KiriKit via
SHIORI_FFMPEG="$PWD" build/engines/KiriKit/Scripts/krkr2/build-framework.sh device simulator
and copy its Vendor/ShioriKrkr.xcframework back to Shiori's Vendor.
Run Scripts/add-privacy-manifests.sh and Scripts/altstore/build.sh again.
Use a clean build/altstore directory to force a full rebuild.

KiriKit/Scripts/krkr2/fetch.sh pins the engine and plug-in repositories
and applies the included patches. SiglusKit/Scripts/siglus/fetch-siglus.sh
pins and patches the upstream engine and audio crate. The siglus_rs folder
also contains the patched Rust sources for inspection. Use the fetch script
to reconstruct the complete build tree. LucaKit/Scripts/luca/fetch-vpx.sh
identifies the VPX and nestegg sources. The FFmpeg in the Ren'Py runtimes
is a separate dependency.
