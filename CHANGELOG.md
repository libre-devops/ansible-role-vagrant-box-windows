# Changelog

Notable changes to this role. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## Unreleased

## 1.1.1 - 2026-12-23

### Fixed

- A new Windows 11 VM no longer stops at "Why did my PC restart?" when the app that runs Windows' setup fails, which happened on about one first boot in 20. A startup task runs setup again and signs the account in. `vagrant_box_windows_retry_setup: false` leaves it out.

## 1.1.0 - 2026-12-23

### Added

- Windows Server. Sysprep clears the built-in Administrator's password, and Windows Server stops at a new VM's first boot to ask for one. The answers now give it `vagrant_box_windows_password`.

### Fixed

- The role waits for Windows to finish installing apps before it runs Sysprep. Run within a few minutes of the account's first sign-in, with updates off, it could remove the apps Sysprep refuses just before OneDrive added another.

### Changed

- Each new VM boots from its disk first. Vagrant makes a Hyper-V VM that tries the network first, which adds a minute to every start of Windows Server.

## 1.0.0 - 2026-12-23

### Added

- The role. It installs updates and the OpenSSH server, writes the answers for each VM's first boot, cleans Windows up and generalises it with Sysprep.
