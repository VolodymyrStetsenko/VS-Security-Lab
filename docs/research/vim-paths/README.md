# Which ruby.vim did the patch change?

**VS Security Lab · Security engineering · 28 December 2026**

Four Vim runtime filenames produced **11 candidates in Debian sid**. Keeping each file's directory reduced the list to **four matching paths**. In trixie, one of those four paths was absent. I would send that case for review before closing an update ticket.

## Scope and control

I used every entry in the [Vim maintainer's six-patch announcement](https://openwall.com/lists/oss-security/2026/12/27/2) dated 27 December 2026, 22:52:31 UTC. I wanted to know how much evidence about runtime files an executable-focused review would retain. The unit is one upstream patch commit. If all six had substantive compiled changes, there would be no runtime-only cases by this definition.

The control was a count of commits touching any C file in `src/`. It returned **6/6**. In all six, the only additions to `src/version.c` were a comment separator and a patch number. Across 19 changed-file entries I set aside six of these markers and seven test-tree entries. Each patch then had one remaining file. Two changed C code and four changed runtime scripts. No mixed or unclassified patches remained. This classification describes these six commits alone. A version marker can still be useful evidence of the upstream release.

| Patch and commit | Advisory | Git timestamp (UTC, 27 Dec) | Remaining file |
|---|---|---|---|
| [9.2.1606](https://github.com/vim/vim/commit/8b3621028b9a3cf13f0096d0f0e19025590d9d92) | [CVE-2026-160590](https://github.com/vim/vim/security/advisories/GHSA-7xr8-23mp-36rv) | 17:34:06 | `runtime/ftplugin/ruby.vim` |
| [9.2.1607](https://github.com/vim/vim/commit/79a9f8873fb53fedc0e2f9a646a1143076ed16ac) | [CVE-2026-160589](https://github.com/vim/vim/security/advisories/GHSA-jph8-cmhh-37fc) | 18:11:00 | `runtime/ftplugin/cucumber.vim` |
| [9.2.1608](https://github.com/vim/vim/commit/d94aed75ce6b32b93d5f76e8a748ae1fd93ef268) | [CVE-2026-160591](https://github.com/vim/vim/security/advisories/GHSA-f7c2-f595-5frh) | 19:57:56 | `src/option.c` |
| [9.2.1609](https://github.com/vim/vim/commit/9d295590fa0677c5c3956c04d15c7033dd470079) | [CVE-2026-160592](https://github.com/vim/vim/security/advisories/GHSA-jjw7-3x6c-rj82) | 20:26:34 | `src/findfile.c` |
| [9.2.1610](https://github.com/vim/vim/commit/0f1ea0ebb826e2587d3d47818976bab9db58e6b8) | [CVE-2026-160593](https://github.com/vim/vim/security/advisories/GHSA-fp5m-83jm-j4j8) | 21:49:17 | `runtime/pack/dist/opt/netrw/autoload/netrw.vim` |
| [9.2.1611](https://github.com/vim/vim/commit/e1995bc9a77f25873afb48c9ae72c4540f7d1efd) | [CVE-2026-160641](https://github.com/vim/vim/security/advisories/GHSA-5q3g-mrj2-w34q) | 22:34:16 | `runtime/autoload/vimgoto.vim` |

## What the package lists show

I compared those four runtime paths with two Debian `vim-runtime` file lists. First I matched the last filename component, case sensitively. Then I removed only the upstream `runtime/` prefix and required the whole remaining path under the package's versioned Vim directory. No fuzzy matches or renames. The two C changes are outside this comparison.

| Filename | sid by name | sid exact | trixie by name | trixie exact |
|---|---:|---:|---:|---:|
| ruby.vim | 4 | 1 | 4 | 1 |
| cucumber.vim | 4 | 1 | 4 | 1 |
| netrw.vim | 2 | 1 | 2 | 1 |
| vimgoto.vim | 1 | 1 | 0 | 0 |
| **Total** | **11** | **4** | **10** | **3** |

For example, both lists contain `ruby.vim` in `compiler/`, `ftplugin/`, `indent/` and `syntax/`. Only `ftplugin/ruby.vim` matches 9.2.1606. I included every filename in the table. Ruby illustrates the largest tie, shared with cucumber. Each suite produced seven additional candidates under filename-only matching.

The [sid list](https://packages.debian.org/sid/all/vim-runtime/filelist) contains 2,345 paths. The [trixie list](https://packages.debian.org/trixie/all/vim-runtime/filelist) contains 2,240. Their [sid](https://packages.debian.org/sid/vim-runtime) and [trixie](https://packages.debian.org/trixie/vim-runtime) package pages displayed `2:9.2.1479-1` and `2:9.1.1230-2+deb13u2` respectively. These are rolling pages retrieved through a web index on 28 December. Cached copies may differ in age. I identify the actual list inputs by digest, without assuming a specific .deb build or a current mirror state.

## Reproduce the count

Run `python3 verify.py` from this directory. Python 3.12.16, standard library only. [inputs.json](inputs.json) contains the six commit IDs, every changed path, version marker deltas, full-list digests and every same-name candidate. [results.csv](results.csv) includes all eight comparisons, including the zero. The offline check recomputes the joins from these extracted rows. It cannot detect an omitted source row on its own.

For a source check, fetch each linked commit by tag and by full SHA and compare the changed paths and the added and removed lines in `src/version.c`. Save every absolute file path from each Debian list as one line in `sid.list` and `trixie.list`. Run `python3 verify.py /path/to/lists`. It sorts the UTF-8 paths with LF endings and one final LF, verifies SHA-256, and reselects the candidates. A changed list stops the check. The complete third-party lists are not redistributed here.

I used automated GitHub retrieval by tag and SHA, repeated the joins with Python and independently counted them with SQLite 3.55.0 over the complete lists. Both counts agreed. These are repeat calculations over public records. No installed editor, package update, running agent or exploit was tested.

## Decision rule

For a package inventory, retain the owning package, runtime root and relative path. Before marking a fix complete, check the distribution's patch record and the file actually loaded. A matching path cannot prove patched contents. An absent path can reflect a different release, layout or backport. This study measures ambiguity in inventory records and makes no determination about the security status of either distribution.
