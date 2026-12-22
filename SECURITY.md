# Security policy

## Reporting a vulnerability

Report vulnerabilities in this role privately, through [GitHub's private vulnerability reporting](https://github.com/libre-devops/ansible-role-vagrant-box-windows/security/advisories/new). Do not open a public issue.

## What the role does to a system

| Step | Effect |
|---|---|
| Account | Uses a `vagrant` administrator with a published password, and two published SSH keys. |
| Remoting | Each VM opens WinRM (HTTP, basic authentication) and OpenSSH to `vagrant_box_windows_remote_addresses`. |
| Local administrators | Get their full rights over the network (`LocalAccountTokenFilterPolicy`), which Vagrant needs. |
| Prepare | Turns off Store updates, consumer apps and automatic BitLocker. Windows Update and Defender stay on. |
| Generalise | Runs Sysprep and shuts the machine down. |

Anyone who can reach a box's WinRM port can sign in with the published password. Run boxes on a private network.
