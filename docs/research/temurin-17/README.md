# Temurin 17 · One destination changed behind 62 matching digest fields

**Volodymyr Stetsenko · VS Security Lab · 26 December 2026**  
Security engineering / Software supply chain

Could a release reviewer flag the changed download address in Adoptium Marketplace metadata without visiting that address?

**Yes, for this historical sample.** I compared the published download URL with two companion links and a separate GitHub release catalog. The same package stood out in all three comparisons. Matching the archive name and its declared digest alone would have missed it. I did not download or hash any JDK archive.

## What the comparison adds

[StepSecurity](https://www.stepsecurity.io/blog/adoptium-ci-compromise-bot-accounts-release-secrets-azure-temurin) had already reported the altered link, the unchanged archive checksum and signature link, and the signing context of [Adoptium PR #336](https://github.com/adoptium/marketplace-data/pull/336). I took that case as known. I measured how selectively a metadata consistency check isolates it across adjacent releases and across revisions. I also checked which update signals stayed unchanged. I did not verify signatures or investigate credentials.

## Sample and result

I selected the named release and the next two entries in the Java 17 index as neighbouring controls. I took every `releases[].binaries[].package` in those three manifests. A package here is a tag and an archive name. I excluded separate installer objects, source archives and other Java lines. The three snapshots cover **62 distinct package keys and 186 observations**, not independent trials.

| Marketplace snapshot | Name matched | Declared SHA-256 matched | Download URL matched | URL agreed with both companion links |
|---|---:|---:|---:|---:|
| [Parent](https://github.com/adoptium/marketplace-data/tree/17a3b7609dc36013749e63d67eaca3e6dbfe5aeb) | 62/62 | 62/62 | 62/62 | 62/62 |
| [Merge](https://github.com/adoptium/marketplace-data/commit/04da77a6724704f9558889340dc55a3bd1d74e36) | 62/62 | 62/62 | 61/62 | 61/62 |
| [Revert](https://github.com/adoptium/marketplace-data/commit/57c12fac9ecea2118d01e4834a1b847c4964f115) | 62/62 | 62/62 | 62/62 | 62/62 |

| GitHub release reference | Assets in catalog | Archive rows | Merge URL matches |
|---|---:|---:|---:|
| [jdk-17.0.21.1+2](https://api.github.com/repos/adoptium/temurin17-binaries/releases/450529749) | 260 | 20 | 19 |
| [jdk-17.0.21+9](https://api.github.com/repos/adoptium/temurin17-binaries/releases/421004792) | 260 | 20 | 20 |
| [jdk-17.0.20.1+1](https://api.github.com/repos/adoptium/temurin17-binaries/releases/373074877) | 282 | 22 | 22 |

**The exception** was `OpenJDK17U-jdk_x64_linux_hotspot_17.0.21.1_2.tar.gz`. In the merge its filename still matched. Its URL pointed away from GitHub. The checksum and signature links still led to the corresponding GitHub assets. Removing their respective suffixes recovered the catalog URL in both cases. No other archive in the sample failed either comparison.

**What a refresh job could miss.** The root index changed, but the Java 17 index retained the same Git blob ID across all three revisions. The release timestamps and all 62 binary timestamps also stayed the same. A process using only the Java 17 index identity or those timestamps to decide whether to recheck a manifest would see no change. This is a conditional observation about the inputs. I did not observe the Marketplace API's refresh decisions.

The merge and revert carry Git committer timestamps of 15:26:50 and 15:31:00 UTC on 24 December 2026. Their 250-second separation does not establish API exposure time. Comparing only the parent and revert would miss the intervening change in the sampled files.

## Method and limits

I joined metadata to [Temurin 17 release assets](https://github.com/adoptium/temurin17-binaries/releases) by release tag and exact asset name. I compared the declared archive SHA-256 to the asset digest field and compared the literal download URL to `browser_download_url`. Separately I checked whether appending `.sha256.txt` and `.sig` to the download URL produced the two listed companion URLs. I checked each companion URL against the catalog too. No redirect resolution, host contact or URL normalization is required for those comparisons.

I read the public GitHub metadata on 26 December 2026. I checked the tag lookups against numeric release IDs and repeated the comparison with Python and JavaScript. GitHub release metadata is mutable and shares a publisher with the Marketplace. It is a second record, not independent proof of what was served on 24 December. A consistent rewrite of all links could pass the companion check. Legitimate mirrors can fail it. The selected controls cannot estimate a production false-positive rate. Nothing here establishes a compromised binary, an affected download, a victim count or cause.

**Engineering decision.** For this release layout, compare the intended destination against a separately maintained release reference before fetching. Review unexplained changes even when the filename and digest fields agree. Retain per-revision manifest identities and verify downloaded bytes against trusted release evidence separately.

## Reproduce

I ran the source comparison on CPython 3.12.16 with standard-library code and locally staged GitHub responses. The direct network mode below uses the same comparison logic. I tested the local import path, not the network transport of the script.

- [records.csv](records.csv) holds all 62 keys, asset IDs, declared digests and SHA-256 fingerprints of exact UTF-8 URL strings. I use fingerprints to keep the external destination out of this report. The last three fields refer to the package URLs at each revision. The two base fields refer to companion URLs with the exact suffix removed.
- [sources.json](sources.json) pins the three commits, five paths per revision, Git blob IDs and three catalog IDs. Git blob IDs check input identity only.
- [verify.py](verify.py) checks the stored table offline. The optional second command rebuilds it from GitHub, checks the indexes and timestamps, and requires byte-for-byte agreement. It only reads GitHub metadata. Run from this directory.

```sh
python3 verify.py
python3 verify.py --fetch
```

The expected URL match counts are 62, 61 and 62. During local validation I also checked that the verifier rejected a removed row, a changed digest and a table with the exceptional URL fingerprint replaced by its parent value. If the upstream catalog changes, investigate the difference before interpreting a failed rebuild.
