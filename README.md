# Staging Shiori on the nVitius fork

This separate branch stages one AltStore Classic preview. The player branch contains the actual contribution. The stable JSON lives on altstore-source.

The workflow uses one reviewed player revision, a matching successful Actions run, and a specific prerelease draft. Review the input revisions, source fingerprints, tag, draft ID and run ID for each new preview before pushing here. The build and source jobs have read access. A separate job attaches the IPA and corresponding source archives to the draft without running their contents.

Publication is manual. Download the draft artifacts, check signing and content, generate altstore.json using the downloaded IPA, and regenerate SHA256SUMS. Verify the draft digests, publish the prerelease and fetch the public files before updating the stable source. Keep prior release URLs available. See [the player build guide](https://github.com/nVitius/shiori/blob/ce90cbd9c75b7a642ebcfe39c8f352eaf89ee68c/Scripts/altstore/README.md).

The Shiori files retain the [Mozilla Public License 2.0](https://github.com/nVitius/shiori/blob/ce90cbd9c75b7a642ebcfe39c8f352eaf89ee68c/LICENSE). Third-party notices are included with the corresponding sources.
