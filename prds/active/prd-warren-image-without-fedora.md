# PRD: Warren from scratch, milestone 5: an image without Fedora packages

Status: approved by the user on 2026-12-30 with the decisions in section 9. Each write to a label is still approved separately (FR-7).

## 1. Introduction

The Warren image of 2026-12-30 (`group-bootstrap=fc45_a327328166ee`) holds 60 packages of our own, Conary, and 133 Fedora RPMs wrapped as Conary packages ("capsules"). The 133 RPMs come from 97 source packages. This milestone brings that number to 0.

The user asked on 2026-12-30 to "look at trying to build as much as possible" from source.

**Not all 97 have to be built.** Most of them are in the image because a Fedora package was compiled with an option that we would not use, or because RPM needs them. 31 are built and 66 are dropped. Appendix A names each one.

| Group | Source packages | What happens |
|---|---|---|
| Needed by the system | 28 | built from source |
| Kept by the user after the survey | 3 | built from source: nghttp2, dhcpcd, python-pip |
| Needed by nothing today | 6 | dropped, nothing is built |
| RPM and what only RPM needs | 28 | dropped when the last capsule is gone |
| SELinux libraries and tools, and what only they need | 8 | leave this image; they come from source in the SELinux milestone |
| Options and alternatives of systemd, cryptsetup and dracut | 7 | option off, or `dbus-daemon` instead |
| Extras of Fedora's cloud-init | 12 | not required by our cloud-init |
| Other options and bundled parts | 5 | option off |

The split was worked out from the requirements in the RPM headers and tried in US-001 on 2026-12-30: an image with the 28 trial builds and no Fedora RPM boots in QEMU and Lima, and the 15 login checks pass.

### Why RPM can go

RPM is in the image for one job: Conary uses its library to install capsules. A test on 2026-12-30 blocked Python's `rpm` module and loaded Conary's client, build and server modules. All of them loaded except `conary/local/rpmcapsule.py`, the capsule code. RPM brings curl, Kerberos, OpenLDAP, GnuPG, GnuTLS and a library written in Rust with it.

RPM does the same in every build root. The 61 Fedora packages in a build root today are Python, RPM, a few systemd libraries, and what these need.

### Words used here

| Word | Meaning |
|---|---|
| capsule | a Fedora RPM wrapped as a Conary package |
| label | a named branch in a repository, such as `repo.warrenlinux.org@warren:1` |
| build root | the clean directory tree in which rMake builds one package |
| the image | what `group-bootstrap` installs, booted in QEMU and Lima |

## 2. Goals

- The image holds 0 Fedora RPMs and no RPM database.
- A build root for a package on `:1` holds 0 Fedora packages.
- The image boots in QEMU and Lima after every group of replacements, and all login checks pass.
- Each package that leaves the image is on a list with the reason.
- No Rust compiler and no LLVM is needed (see 6.2; US-001 confirms it).

## 3. User stories

The order is the build order. A story ends with an image that boots, unless it says otherwise.

### US-001: Survey and trial builds
**Description:** As the maintainer, I want to know that the split in Appendix A works, so that no package is published and then found to be missing something.

**Acceptance criteria:**
- [ ] `core-packages.toml` lists the 28 packages and their build tools, with version, source, licence, options and required patches. `build_order.py` prints an order and reports no cycle.
- [ ] Each of the 28 compiles once with exactly the tools listed. Nothing is committed.
- [ ] Every package of the other six groups has a line in `dropped-packages.txt`: name, group and reason. A test fails when one of the 97 is in neither list.
- [ ] The survey says, with the evidence, whether Rust or LLVM is needed by any of the 28 with the options chosen.
- [ ] A list of what each switched-off option removes for a user is in `docs/build-notes.md`. The user reads it before US-002 starts.

### US-002: Corrections and packages that nothing needs
**Description:** As the maintainer, I want the known faults and the unused packages out of the way first.

**Acceptance criteria:**
- [ ] **`ca-certificates` records mode 0555 for `/etc/pki/ca-trust/extracted/pem/directory-hash`.** It records 0755 now, and `trust extract` changes it. A new build is on `:1`, the entry for that directory is removed from `ACCEPTED` in `root_checks.py`, and check 3 of `install-root.sh` passes without it. (Task 27.1 in `prds/TASKS.md`; skip it here if that is done.)
- [ ] A second run of `update-ca-trust`, by root and by the ordinary user of a build root, still succeeds with the directory at 0555.
- [ ] fips-provider, fuse3, gnulib-l10n, libnsl2, libtirpc and pkgconf are not in the image. The dependency check of the group passes without them.
- [ ] `group-warren-test` no longer names `warren-tag-handlers` and `chrony`, which are in `group-bootstrap` now.

### US-003: Python
**Description:** As the maintainer, I want Python from source, because Conary, cloud-init, meson and the build of systemd need it.

**Acceptance criteria:**
- [ ] mpdecimal and Python 3.15 are on `:1`, linked with our openssl, libffi, sqlite, expat, readline, ncurses, gdbm, bzip2, xz and zstd.
- [ ] Upstream's test suite runs during the build. Every test that is left out is on a list with a reason.
- [ ] pycryptodomex uses its own copy of libtomcrypt. libtomcrypt and libtommath are not in the image.
- [ ] Conary, cooked against our Python, passes `check-conary.sh`, and the results of its test suite are those of the recorded baseline.
- [ ] Python looks for the wheel of pip in `/usr/share/python-wheels` (US-013).
- [ ] The Python capsules that remain (cloud-init and its modules, RPM's module) import with our Python.

### US-004: Python modules
**Acceptance criteria:**
- [ ] libyaml, PyYAML, configobj, jinja2, markupsafe, jsonpatch, jsonpointer, oauthlib, requests, charset-normalizer, idna and urllib3 are on `:1`. The tools that build them are on `:1-devel`.
- [ ] No module contains a program or library compiled elsewhere. A check in the recipe fails on an ELF file in the source archive.
- [ ] requests verifies TLS with the certificates of our `ca-certificates`: a request to a server with an unknown certificate fails. The module certifi is not installed.

### US-005: Small libraries
**Acceptance criteria:**
- [ ] libtasn1, p11-kit, libunistring and libidn2 are on `:1`, with test results in the build notes.
- [ ] `trust extract` of our p11-kit writes the same certificate files as the one of Fedora does.

### US-006: D-Bus and systemd
**Description:** As the maintainer, I want systemd from source. Its nine RPMs share one private library and are replaced together.

**Acceptance criteria:**
- [ ] The system bus and all parts of systemd that the image uses (init, udev, networkd, resolved, sysusers, PAM module, boot loader) are on `:1`; the development files are on `:1-devel`. `systemd-devel` of Fedora is no longer allowed in any build root.
- [ ] util-linux and procps-ng are built again with systemd support. systemd is built with our util-linux first, so there is no cycle.
- [ ] `systemctl list-unit-files --state=enabled` in the image gives the same list as before, or each difference is explained.
- [ ] The update from the previous image to this one is tried on a running system with `live-updates.sh`: the bus and ssh stay up, and a rollback works.
- [ ] `dbus-daemon-launch-helper` is not built, so no setuid program is added.
- [ ] The libraries that systemd loads at run time (`.note.dlopen`) are requirements of the package, because Conary's ELF requirements do not see them.
- [ ] The 15 login checks and `systemctl --failed` are clean.

### US-007: cloud-init
**Acceptance criteria:**
- [ ] cloud-init is on `:1` with `distro: warren`, or keeps `distro: fedora` with the reason in the recipe.
- [ ] The units of its four stages start through a helper of our own instead of `nc`, which is dropped with netcat. Each unit fails when its stage fails, and when the main process ends early. (Found in US-001: without `nc` every stage ends with success and does nothing.)
- [ ] The Fedora templates for chrony and ntp are not in the image.
- [ ] Lima's user is created, its key works, and the host name is set, in the VM.
- [ ] A malformed cloud-config is reported in the log. (Without the module jsonschema, cloud-init does not check a configuration against its schema. The survey says what is reported instead.)

### US-008: Kernel, dracut and keyboard maps
**Acceptance criteria:**
- [ ] The kernel is on `:1`, built with our gcc. Its configuration is in the recipe, and every difference from Fedora's configuration has a comment.
- [ ] Modules are signed with a key made during the build. The private key is not in any package, log or `:debuginfo`; a check of the changeset proves it.
- [ ] The boot log contains no "Fedora": `grep -i fedora work/boot-qemu.log` finds nothing.
- [ ] kbd and dracut are on `:1`. The initramfs is built in the image by our dracut without libkcapi, cryptsetup and lvm2.
- [ ] A kernel update keeps the previous kernel, and the boot menu can start it.

### US-009: Build roots without Fedora
**Description:** As the maintainer, I want a build to use only our own packages, so that nothing of Fedora can end up in a package.

**Acceptance criteria:**
- [ ] Conary's package does not require RPM. RPM's Python module becomes optional, and installing a capsule without it stops with a message that names the missing module.
- [ ] A build root with Conary, conary-policy and our Python installs with no trove of a `localhost@bootstrap:` label.
- [ ] `fedora-build-capsules.txt` names no package, and a test keeps it so.
- [ ] bash, openssl and systemd are rebuilt in such a build root in a dry run, with the test results of the published builds.

### US-010: Image without RPM
**Acceptance criteria:**
- [ ] `group-bootstrap` has no member from `localhost@bootstrap:`, and is committed on `repo.warrenlinux.org@warren:1`.
- [ ] The image has no `rpm` program, no RPM database and none of the 28 packages of the RPM group.
- [ ] curl is on `:1`, built with our openssl, zlib and nghttp2 and none of Fedora's other libraries. A request with HTTP/2 works. It replaces Fedora's curl when RPM leaves, because RPM's libraries need the options of Fedora's build. It verifies TLS with our `ca-certificates`.
- [ ] `install-root.sh` passes with a manifest of 0 RPMs. The check "no Fedora package that Warren builds" is replaced by "no RPM database and no capsule".
- [ ] Inside the booted image, `conary update` and `conary rollback` of a package work.

### US-011: Toolchain without Fedora
**Acceptance criteria:**
- [ ] gcc, glibc and binutils are rebuilt in build roots without a Fedora package, and `compare_stages.py` shows no unexplained difference from the published ones.
- [ ] The build notes say which Fedora programs the first Warren toolchain was built with. That history stays: it cannot be rebuilt away without another starting compiler.

### US-012: Final proof
**Acceptance criteria:**
- [ ] From an empty root the group installs and boots in QEMU and Lima. The login checks pass, a host name is looked up and the clock is synchronised.
- [ ] The README has the new counts, and "Most of the image is still Fedora's binaries" is gone.
- [ ] A backup is made and its time is recorded.

### US-013: HTTP/2, DHCP client and pip
**Description:** As a user, I want HTTP/2 in curl, an image that can start on a cloud, and pip in virtual environments. nghttp2 is needed by US-010, dhcpcd by US-007, and pip needs the Python of US-003.

**Acceptance criteria:**
- [ ] nghttp2 is on `:1`, with its library only and upstream's tests.
- [ ] dhcpcd is on `:1` and in the image. Its service is disabled, its user comes from `sysusers.d`, and systemd-networkd still runs the network after boot.
- [ ] cloud-init gets an address with dhcpcd in a VM on a network with a DHCP server. A start on a real cloud server is a separate test, which the user approves because it costs money.
- [ ] python-pip is on `:1` and not in the image. After `conary update python-pip`, `python3 -m venv` makes an environment with a working pip. Without the package, the error names what is missing.
- [ ] No Windows program of the source archive is in the package.

### US-014: Kernel with all drivers
**Description:** As a user with a real ARM machine, I want a kernel with the drivers that the small one leaves out.

**Acceptance criteria:**
- [ ] `kernel-full` is on `:1`, from the source and recipe settings of the kernel of US-008 with Fedora's configuration. The options that need Rust, BTF or a tool we do not have are off, each with a comment.
- [ ] Build time, disk space and package size are recorded.
- [ ] The two kernels can be installed side by side, and the boot menu starts either. The image keeps the small one.
- [ ] The firmware files are a package of their own, with the licence of each file. They are vendor files and are not built from source; the build notes say so.
- [ ] It boots in QEMU. A test on real hardware waits for a machine and is recorded as open until then.

## 4. Functional requirements

- FR-1: Every source archive is pinned by SHA-256 and checked against upstream's signature where one exists. A missing check is recorded in the recipe.
- FR-2: Recipes are written for Warren. Fedora's spec files are a reference for options and patches.
- FR-3: Upstream's tests run during the build. A test that does not run is on a list with a reason. No failing test is skipped without one.
- FR-4: SELinux support stays behind `Use.selinux` in every recipe that has it. It is off here.
- FR-5: A package is committed only after an image with it boots.
- FR-6: Nothing is removed from any label. "Dropped" means that the image group no longer names the package.
- FR-7: Each write to a label, and each new Fedora package in a build root, is approved by the user first.
- FR-8: Library names and symbol versions stay those of Fedora 45 until US-010, because the remaining capsules need them.
- FR-9: Compiled packages keep AArch64 branch protection.

## 5. Non-goals

- SELinux libraries, tools and policy. They have a milestone of their own.
- Disk encryption, LVM, TPM and XFS in the image. They are follow-up work, as are `gpg`, `nc`, and HTTP/3, sftp and Kerberos in curl.
- RPM. Conary replaces it.
- x86_64, an installer, a desktop, and tests on hardware other than the virtual machines used now.
- An update policy for security fixes. It is needed before anyone else uses Warren, most of all for the kernel, OpenSSL and Python.
- Signing and the public server. They are phase 24 of the current plan and can run beside this one.

## 6. Technical considerations

### 6.1 Order

Python comes first: meson and systemd's build need it, and Conary runs on it. systemd follows, then cloud-init, the kernel and dracut. RPM can leave only when the last capsule has. US-005 can run beside US-003 and US-004.

The password quality check (task 26.1, cracklib and libpwquality) is planned already. It counts for two of the 28 and is not repeated here.

### 6.2 Rust and LLVM

Fedora's packages of the kernel, dbus-broker, dracut, rpds-py and rpm-sequoia use Rust to build, and systemd, libkcapi and dbus-broker use clang. A Rust compiler can only be built with an earlier Rust compiler, so it needs a binary from upstream or a long chain of its own.

- rpm-sequoia and libkcapi leave with their groups.
- rpds-py is needed only by the schema check of cloud-init.
- The Rust parts of the kernel and dracut, and the BPF programs of systemd that need clang, are options.
- **dbus-broker 37 requires Rust.** Warren uses `dbus-daemon` of the D-Bus project instead. It is written in C and comes from the source package `dbus`, which is on the list already.

### 6.3 Known risks

| Risk | What we do |
|---|---|
| A package that is dropped is needed after all | US-001 installs an image without them before anything is published |
| A faulty systemd or PAM module locks us out of the image | The previous image is kept, and console login through QEMU is checked first |
| Conary cannot repair a system whose Python is broken | An update of Python is tried in a clone of the image first, with a rollback |
| The kernel build is too large for the build machine (8 CPUs, 12 GiB) | US-001 measures time and disk space with the chosen configuration |
| Conary's own tests need RPM | The test container keeps Fedora's RPM. Only the image and the build roots lose it |

## 7. Success metrics

- Fedora RPMs in the image: 133 now, 0 at the end.
- Fedora packages in a build root of stage 3: 61 now, 0 at the end.
- Source packages in the image that no longer come from Fedora: 97 of 97.
- Login checks: all pass in every step.

## 8. What this does not prove

The first Warren toolchain was compiled with Fedora's compiler, and the build container is a Fedora system. At the end the image holds no Fedora file, but its history begins with Fedora.

## 9. Decisions of the user (2026-12-30)

1. **Scope.** 28 packages are built and 69 are dropped (31 and 66 since decision 6). This changes the decision of 2026-12-26 to keep the image's list of packages.
2. **curl.** Kept, as a small build of our own.
3. **D-Bus.** `dbus-daemon`, because dbus-broker needs Rust.
4. **Kernel.** Fedora 45's version, with its configuration reduced to what the virtual machines need.
5. **Manual pages.** Those of systemd, dracut and D-Bus are left out for now. They need DocBook tools that we do not have.
6. **After the survey.** nghttp2, dhcpcd and python-pip are built as well, and a second kernel package has all drivers. RPM is left out. The other losses in the survey's table are accepted for this milestone; the ones to bring back later are listed in section 5 and in `prds/TASKS.md`.

## Appendix A: the 97 source packages

**Built from source (28).** cloud-init, cracklib, curl, dbus, dracut, kbd, kernel, libidn2, libpwquality, libtasn1, libunistring, libyaml, mpdecimal, p11-kit, PyYAML, python-charset-normalizer, python-configobj, python-idna, python-jinja2, python-jsonpatch, python-jsonpointer, python-markupsafe, python-oauthlib, python-pycryptodomex, python-requests, python-urllib3, python3.15, systemd.

**Kept by the user after the survey (3).** dhcpcd, nghttp2, python-pip.

**Needed by nothing today (6).** fips-provider, fuse3, gnulib-l10n, libnsl2, libtirpc (only libnsl2 needs it), pkgconf. Our own packages replaced the ones that needed them.

**RPM and what only RPM needs (28).** brotli, cyrus-sasl, fsverity-utils, gnupg2, gnutls, ima-evm-utils, krb5, libarchive, libassuan, libcbor, libevent, libfido2, libgcrypt, libgpg-error, libksba, libpsl, libssh, libtool (its library libltdl), libverto, lua, nettle, nghttp3, ngtcp2, npth, openldap, publicsuffix-list, rpm, rust-rpm-sequoia.

**SELinux and what only it needs (8).** audit, checkpolicy, libselinux, libsemanage, libsepol, policycoreutils, python-distro, setools.

**Options and alternatives of systemd and dracut (7).** cryptsetup, dbus-broker, libbpf, libkcapi, libusb1, lvm2, tpm2-tss.

**Extras of Fedora's cloud-init (12).** inih, libbsd, libmd, libretls, netcat, python-attrs, python-jsonschema, python-jsonschema-specifications, python-referencing, python-rpds-py, userspace-rcu, xfsprogs.

**Other options and bundled parts (5).** libtomcrypt and libtommath (pycryptodomex has its own copy), libxkbcommon, libxml2 and xkeyboard-config (an option of kbd).
