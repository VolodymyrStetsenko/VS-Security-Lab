# When an Ubuntu inventory join returns zero

I measured whether an exact package-name join changes what reaches a patch review queue. In a seven-day comparison, 18 of 174 applicable notice–manifest pairs went from zero candidates to at least one when I handled the terminal `:amd64` qualifier separately. Five notices account for those 18 pairs. One accounts for nine.

I used public Canonical records. My contribution is the paired comparison, including the negative result, two implementations and the input snapshot. I used AI assistance for data collection, code, calculations and writing. I make no claim of a newly discovered vulnerability, a scanner defect or a count of exposed machines.

## Question and selection

I first asked whether a live-server installer manifest substituted for an Ubuntu Server cloud manifest changes a binary version screening decision. I fixed the 24-hour window at 28 December 2026 14:15:53 UTC through 29 December 14:15:53 UTC, end exclusive. I used publication timestamps, which do not date any exploitation. The three notices were [rsyslog](https://ubuntu.com/security/notices/USN-9930-1), [libjxl](https://ubuntu.com/security/notices/USN-9931-1) and [CharLS](https://ubuntu.com/security/notices/USN-9932-1). On all ten covered notice–series pairs, Server and Cloud agreed. Both produced candidates on three and neither did on seven.

I noticed an exploratory difference on Desktop. Before measuring its recurrence I fixed a separate comparison on **all** public notices published from 22 December 00:00 UTC through 29 December 00:00 UTC, end exclusive. A single zero-to-positive change would show recurrence. Zero would refute it in this sample. The periods overlap for part of 28 December but share zero notice IDs. I reused the same manifests. The observations are correlated.

I selected the latest stable amd64 Desktop and live-server point filenames in the official 22.04, 24.04, 26.04 and 26.10 listings at collection, plus the latest dated standard amd64 Server cloud releases listed for each series. An installer inventory can differ from an installed system. The 12 manifests include 12,665 Debian package rows after excluding 70 snap records. I found no collisions after splitting the qualifier.

## Measurement

I paired a notice with an inventory only when its release section exists for that series. I kept every binary row including hidden display rows and every pocket, excluded source rows, and repeated the calculation on visible binaries only. I used 3,167 binary reference rows before crossing with the three media types. I retained an explicit NA for missing series. A case enters review if at least one matching listed version is strictly lower than the published version according to Debian ordering. I changed only the join key.

- Literal comparison uses the entire first manifest field.
- The alternative separates exactly one terminal `:amd64` in these amd64-only lists. I keep the original identifier in the results. I would keep architecture as its own field and check release and architecture compatibility before matching mixed inventories. [Debian documents this qualifier](https://manpages.debian.org/trixie/dpkg/dpkg-query.1.en.html#binary:Package).

| Sample and filter | Notices | All pairs | NA | Eligible | Zero on both | Positive on both | Added | Lost | Lower rows literal → split |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Current, all | 3 | 36 | 6 | 30 | 19 | 9 | 2 | 0 | 9 → 13 |
| Current, visible | 3 | 36 | 6 | 30 | 19 | 9 | 2 | 0 | 9 → 13 |
| Earlier, all | 46 | 552 | 378 | 174 | 101 | 55 | 18 | 0 | 138 → 210 |
| Earlier, visible | 46 | 552 | 378 | 174 | 104 | 47 | 23 | 0 | 49 → 96 |

In the earlier sample 35 of 46 notices had at least one covered series. The 18 added pairs split into 10/58 Desktop, 4/58 cloud and 4/58 live-server. With all binary rows, all 223 matched versions across both periods were lower. There were zero equal or higher matches, so this sample cannot validate that boundary. Zero candidates can mean a naming difference, absent binary or different packaging. These records alone cannot establish patch status, runtime exposure, reachability, package origin or entitlement.

I selected [USN-9925-1](https://ubuntu.com/security/notices/USN-9925-1) because it contributed the largest number of switches. The 24.04 cloud list has `libexpat1:amd64` at `2.6.1-2ubuntu0.9`. The notice names `libexpat1` at `2.6.1-2ubuntu0.10`. The literal join produces no row. Splitting the qualifier produces one. Excluding the entire notice after observing its weight leaves 9 switches in 165 eligible pairs. The two current switches both come from USN-9931-1 on 26.04 and 26.10 Desktop. I would add an inventory ingestion check for qualified names before interpreting an empty review queue.

## Reproduction

I collected the first three public [Ubuntu notice feed](https://ubuntu.com/security/notices.json?limit=20) pages on 29 December 2026 and checked the selected records against all 49 individual JSON endpoints. I compared ID, publication timestamp, visibility of the notice and selected per-series binary fields. The feed changes over time. In [sources.json](sources.json) I recorded the page offsets, dated or versioned manifest links, notice endpoints, publication timestamps and raw SHA-256 digests. I froze just the package facts, release keys and provenance as JSON compressed with zlib and encoded in Base64. The snapshot contains data only.

I used Debian 13 amd64, Python 3.12.16 standard library, dpkg 1.22.22, Perl 5.40.1, Dpkg::Version 1.03, JSON::PP 4.16 and curl 8.14.1. I used no model inference in the measurement. Run in a fresh copy of this directory with no input subdirectory. I check the stored tables before and after recomputing them.

```sh
set -eu
sha256sum -c SHA256SUMS
python3 snapshot.py
python3 measure.py
perl confirm.pl
sha256sum -c SHA256SUMS
```

In a second clean copy, substitute `python3 inputs.py && python3 snapshot.py check` for `python3 snapshot.py` to retrieve all 61 primary inputs and compare the facts. Retrieval fails on changed bytes, including upstream revisions. It does not request the rolling feed again.

I independently parsed the package lists with Perl and used Dpkg::Version in place of dpkg's CLI. Both implementations agreed on all 1,176 [case rows](cases.csv) across both filters and all 223 [matched binary rows](matches.csv). These are recalculations of one data collection. Both consume the same selected notice records and Debian version semantics. In the cases table, literal means at least one literal hit, added means a newly positive pair, none means neither and NA means no release section. In the matches table, visible, exact and lower are binary indicators. The two tables include the full sample, with no subsampling of successes.
