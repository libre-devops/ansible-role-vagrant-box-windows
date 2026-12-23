# Changelog

Notable changes to this role. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## Unreleased

### Added

- Windows Server. Sysprep clears the built-in Administrator's password, and Windows Server stops at a new VM's first boot to ask for one. The answers now give it `vagrant_box_windows_password`.

### Changed

- Each new VM boots from its disk first. Vagrant makes a Hyper-V VM that tries the network first, which added a minute to every start.

## 1.0.0 - 2026-12-23

### Added

- The role. It installs updates and the OpenSSH server, writes the answers for each VM's first boot, cleans Windows up and generalises it with Sysprep.
