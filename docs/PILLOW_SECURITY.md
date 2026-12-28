# Temporary source build of Pillow

CVE-2026-137940 / [GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) affects Pillow up through 13.0.0. As of December 28, 2026 no patched release is published. The upstream maintainer merged the actual fix in [commit f1d7ae1](https://github.com/python-pillow/Pillow/commit/f1d7ae17507a9131ee5f7599dd045a6ef4d40e08). This temporary source requirement builds that immutable revision without altering the package version, which is 13.1.0.dev0.

Every modified Ubuntu image-test job installs native codec development headers, builds the pinned source, checks the installed PEP 610 URL and commit, and exercises both overflow regressions. The two security gates keep their existing PyPI audit and additionally require a strict OSV package audit. PyPI does not catalogue unreleased builds; that limitation is not evidence of a clean audit. Neither audit is permitted to ignore a vulnerability. A prerelease carries compatibility risk and is not a general security guarantee.

Mac: install Apple's free Command Line Tools and the relevant native image library headers, for example using Homebrew (jpeg-turbo, zlib, libtiff, little-cms2, webp, openjpeg, freetype). Run the standard Motion-1 setup, which uses the source requirement. No paid tooling is required. Install may take longer than a binary wheel.

When an official patched release is verified, replace the source pin with the published release range and update the verification to use the official release plus the regression test. Do not remove either audit until published dependency coverage is confirmed. See issue #575.
