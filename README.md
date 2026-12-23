<div align="center">
  <a href="https://libredevops.org">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://libredevops.org/assets/libre-devops-white.png">
      <img alt="Libre DevOps" src="https://libredevops.org/assets/libre-devops-black.png" width="300">
    </picture>
  </a>
</div>

# Ansible Role: Vagrant box (Windows)

Turns a Windows installation into the disk of a Vagrant box: every update, OpenSSH and WinRM for Vagrant, the answers for each VM's first boot, then Sysprep.

[![CI](https://github.com/libre-devops/ansible-role-vagrant-box-windows/actions/workflows/ci.yml/badge.svg)](https://github.com/libre-devops/ansible-role-vagrant-box-windows/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/libre-devops/ansible-role-vagrant-box-windows?sort=semver&label=release)](https://github.com/libre-devops/ansible-role-vagrant-box-windows/releases/latest)
[![Galaxy](https://img.shields.io/badge/galaxy-libre__devops.vagrant__box__windows-EE0000?logo=ansible&logoColor=white)](https://galaxy.ansible.com/ui/standalone/roles/libre_devops/vagrant_box_windows/documentation/)
[![Licence](https://img.shields.io/github/license/libre-devops/ansible-role-vagrant-box-windows)](./LICENSE)

---

## What it does

| Step | What it does |
|---|---|
| Prepare | Stops the Store's updates, consumer apps and automatic BitLocker, each of which makes Sysprep fail. |
| Updates | Installs everything Windows Update offers, Defender's platform included, restarting as often as it takes. |
| OpenSSH | Installs Windows' OpenSSH server with PowerShell as its shell, and lets Vagrant's two well-known public keys in. |
| First boot | Writes the answers each new VM starts with: its own name and SID, the `vagrant` administrator, its disk as the first thing to boot from, and no questions. |
| Clean | Removes superseded updates, downloads, temporary files and event logs. |
| Generalise | Turns WinRM and OpenSSH off, then runs Sysprep, which shuts the VM down. Each new VM signs `vagrant` in once, when its own setup has finished, and that turns them on. |

It does not install Windows or pack the box. [vagrant-boxes](https://github.com/libre-devops/vagrant-boxes) does both, on Hyper-V.

## Contents

- [Requirements](#requirements)
- [Supported platforms](#supported-platforms)
- [Installation](#installation)
- [Quick start](#quick-start)
- [Role variables](#role-variables)
- [The result](#the-result)
- [Security](#security)
- [Testing](#testing)
- [Developing](#developing)
- [Releasing](#releasing)

## Requirements

| What | Detail |
|---|---|
| Control node | `ansible-core` 2.16 or later, with `pywinrm`. |
| Collections | `ansible.windows`, and `community.windows` for Sysprep's task. |
| Windows | A fresh installation reached over WinRM with an account that has administrator rights, and the `vagrant` account already made as a local administrator. The answer file that installs Windows can do both. |
| Network | Windows Update, for updates and the OpenSSH server. |

The role generalises the machine and shuts it down. Run it on a build VM, never on a machine you use.

## Supported platforms

| Platform | Tested |
|---|---|
| Windows 11 Pro | By hand, as a box on Hyper-V |
| Windows Server 2025 Standard, with the desktop | By hand, as a box on Hyper-V |

Other editions, Server Core among them, are not tested.

Two things to know:

- Sysprep uses up one of Windows' licence resets. The Windows Server 2025 evaluation has none left afterwards, so Sysprep fails with `0xc004d307` in a VM made from the image.
- The app that runs Windows 11's setup fails on about one new VM in 20. Windows then restarts and waits at "Why did my PC restart?" for a click. A startup task runs setup again and signs the account in, so that VM takes up to four minutes longer to come up. `C:\Windows\Setup\Scripts\Watch-FirstBoot.log` says if it happened. The task removes itself once WinRM is open, and `vagrant_box_windows_retry_setup: false` leaves it out.

## Installation

```bash
ansible-galaxy role install libre_devops.vagrant_box_windows
ansible-galaxy collection install ansible.windows community.windows
```

To install from GitHub pinned to a release tag, use [`examples/requirements.yml`](./examples/requirements.yml). To use the role without Galaxy, see [`docs/using-without-galaxy.md`](./docs/using-without-galaxy.md).

## Quick start

```yaml
- name: Make a Vagrant box
  hosts: windows_build
  gather_facts: false
  roles:
    - role: libre_devops.vagrant_box_windows
      vars:
        vagrant_box_windows_record:
          BOX: example/windows-11
          VERSION: 1.0.0
```

When the VM has shut down, its disk is ready to pack. Set `vagrant_box_windows_generalise: false` to run everything except the last step, which leaves the VM running to look at.

## Role variables

| Variable | Default | Purpose |
|---|---|---|
| `vagrant_box_windows_user` | `vagrant` | The account Vagrant signs in with. It must be a local administrator already. |
| `vagrant_box_windows_password` | `vagrant` | Its password, which goes into the answers for each VM's first boot. On Windows Server, the built-in Administrator gets it too. |
| `vagrant_box_windows_authorized_keys` | Vagrant's two well-known keys | The public keys OpenSSH accepts for administrators, one to a line. |
| `vagrant_box_windows_updates` | `true` | Install every update Windows Update offers, restarting as often as it takes. |
| `vagrant_box_windows_updates_reject` | `[Preview]` | Leave out updates whose titles match one of these expressions. |
| `vagrant_box_windows_updates_rounds` | `2` | How many times to look for updates. Installing some makes others available. |
| `vagrant_box_windows_openssh` | `true` | Install Windows' OpenSSH server, with PowerShell as its shell. |
| `vagrant_box_windows_remote_addresses` | The VM's subnet and the private ranges | The addresses WinRM and OpenSSH take connections from. |
| `vagrant_box_windows_time_zone` | `GMT Standard Time` | The time zone of each VM. |
| `vagrant_box_windows_locale` | `en-GB` | The formats, keyboard and system locale of each VM. |
| `vagrant_box_windows_ui_language` | `en-US` | The display language of each VM. The installation must have it. |
| `vagrant_box_windows_retry_setup` | `true` | Run Windows' own setup again on a VM where it fails at the first boot. |
| `vagrant_box_windows_record` | `{}` | What the box is, written to `C:\ProgramData\vagrant-box.txt` as `KEY=value` lines. Empty writes none. |
| `vagrant_box_windows_clean` | `true` | Remove superseded updates, downloads, temporary files and event logs, so the box is small. |
| `vagrant_box_windows_generalise` | `true` | Generalise Windows with Sysprep and shut the VM down, as the last step. |

## The result

The role leaves what it built in `vagrant_box_windows_result`: `windows` (the release and build number), `edition` and `defender` (the platform version).

## Security

A Vagrant box has a published user name, password and SSH keys, because that is how Vagrant signs in to one it has never seen. On Windows the password also works over WinRM, unencrypted, which is what Vagrant's WinRM communicator uses. `vagrant_box_windows_remote_addresses` limits who can connect to the VM's subnet and the private ranges. Run a box on a private network, and never forward its ports.

Do not onboard the build VM to anything. Every VM made from the box would share the identity.

A box holds a copy of Windows, so Microsoft's licence terms decide who you may give it to.

## Testing

`just unit` renders the templates and checks them: the answers are well-formed XML that asks nothing, values with markup in them survive, and remoting opens only to the addresses given. `just lint-powershell` runs PSScriptAnalyzer over the PowerShell in the tasks and templates.

There is no container test, since the role needs a whole Windows installation. [vagrant-boxes](https://github.com/libre-devops/vagrant-boxes) builds and tests a box with it.

## Developing

You need [uv](https://docs.astral.sh/uv/) and [just](https://github.com/casey/just), and [podman](https://podman.io/) or Docker for the PowerShell lint. CI runs the same recipes.

| Recipe | What it does |
|---|---|
| `just deps` | Installs the pinned Python tools (`uv.lock`) and the collections into `.ansible/`. |
| `just lint` | `yamllint`, `ansible-lint` on the production profile, `ruff` and `zizmor`. |
| `just unit` | Renders the templates and checks them. |
| `just lint-powershell` | PSScriptAnalyzer, in the Libre DevOps [powershell image](https://github.com/libre-devops/container-images). |
| `just live <inventory> [args]` | Runs [`examples/playbook.yml`](./examples/playbook.yml) on a real build VM. |

## Releasing

1. Move the Unreleased entries in [`CHANGELOG.md`](./CHANGELOG.md) under the new version.
2. Run `just release 1.2.3`. It tags the commit and pushes the tag.
3. The Release workflow creates the GitHub release, imports the tag into Galaxy and installs it back from Galaxy to check. It needs the `GALAXY_API_KEY` secret from the libre-devops organisation.

## Licence

[MIT](./LICENSE).
