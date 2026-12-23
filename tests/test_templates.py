"""Renders the role's templates and scripts and checks them without a Windows machine."""

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

ROOT = Path(__file__).resolve().parent.parent
NS = {"u": "urn:schemas-microsoft-com:unattend"}


def defaults():
    return yaml.safe_load((ROOT / "defaults" / "main.yml").read_text())


def render(name, **variables):
    # As Ansible's template module sets Jinja up.
    env = Environment(
        loader=FileSystemLoader(ROOT / "templates"),
        undefined=StrictUndefined,
        trim_blocks=True,
        keep_trailing_newline=True,
    )
    env.filters["bool"] = bool
    env.filters["regex_replace"] = lambda value, pattern, replacement: re.sub(pattern, replacement, value)
    return env.get_template(f"{name}.j2").render(defaults() | {"__vagrant_box_windows_server": False} | variables)


def answer(root, path):
    element = root.find(path, NS)
    assert element is not None, path
    return element.text


def test_the_answers_are_well_formed_and_ask_nothing():
    root = ET.fromstring(render("unattend.xml").encode())
    assert answer(root, ".//u:ComputerName") == "*"
    assert answer(root, ".//u:LocalAccount/u:Name") == "vagrant"
    assert answer(root, ".//u:LocalAccount/u:Group") == "Administrators"
    assert answer(root, ".//u:TimeZone") == "GMT Standard Time"
    for page in ("HideEULAPage", "HideOnlineAccountScreens", "HideWirelessSetupInOOBE"):
        assert answer(root, f".//u:{page}") == "true"


def test_a_password_with_markup_in_it_survives():
    password = "a<b&c>\"d'"
    root = ET.fromstring(render("unattend.xml", vagrant_box_windows_password=password).encode())
    assert answer(root, ".//u:LocalAccount/u:Password/u:Value") == password
    assert answer(root, ".//u:AutoLogon/u:Password/u:Value") == password


@pytest.mark.parametrize("server", [True, False])
def test_only_windows_server_is_given_an_administrator_password(server):
    given = {"vagrant_box_windows_password": "a<b", "__vagrant_box_windows_server": server}
    root = ET.fromstring(render("unattend.xml", **given).encode())
    passwords = [value.text for value in root.findall(".//u:AdministratorPassword/u:Value", NS)]
    assert passwords == (["a<b"] if server else [])


def test_remoting_opens_at_one_automatic_sign_in_of_the_boxs_account():
    root = ET.fromstring(render("unattend.xml", vagrant_box_windows_user="someone").encode())
    assert answer(root, ".//u:AutoLogon/u:Username") == "someone"
    assert answer(root, ".//u:AutoLogon/u:LogonCount") == "1"
    script = answer(root, ".//u:FirstLogonCommands/u:SynchronousCommand/u:CommandLine").split()[-1]
    assert f"dest: {script}\n" in (ROOT / "tasks" / "first_boot.yml").read_text()


def test_a_new_vm_boots_from_its_disk_first():
    root = ET.fromstring(render("unattend.xml").encode())
    command = answer(root, "u:settings[@pass='specialize']//u:RunSynchronousCommand/u:Path")
    assert command == "bcdedit.exe /set {fwbootmgr} displayorder {bootmgr} /addfirst"


def test_only_the_passes_sysprep_leaves_are_answered():
    root = ET.fromstring(render("unattend.xml").encode())
    assert [settings.get("pass") for settings in root.findall("u:settings", NS)] == ["specialize", "oobeSystem"]


def test_remoting_opens_to_the_addresses_given():
    script = render("Open-Remoting.ps1", vagrant_box_windows_remote_addresses=["LocalSubnet", "192.0.2.0/24"])
    assert "$allowed = 'LocalSubnet', '192.0.2.0/24'\n" in script
    assert script.count("-RemoteAddress $allowed") == 2


@pytest.mark.parametrize("openssh", [True, False])
def test_sshd_is_started_only_when_it_is_installed(openssh):
    script = render("Open-Remoting.ps1", vagrant_box_windows_openssh=openssh)
    assert ("Start-Service -Name sshd" in script) is openssh
    # Vagrant starts as soon as WinRM answers, so everything else is ready before it.
    assert script.index("Enable-PSRemoting") > script.find("Start-Service -Name sshd")


def test_the_first_boot_watcher_is_started_from_where_it_is_written():
    tasks = {
        task["name"]: task
        for name in ("first_boot", "generalise")
        for task in yaml.safe_load((ROOT / "tasks" / f"{name}.yml").read_text())
    }
    written = tasks["Write the script that runs Windows' setup again when it fails"]
    started = tasks["Watch each VM's first boot"]
    task = started["community.windows.win_scheduled_task"]
    assert task["actions"][0]["arguments"].split()[-1] == written["ansible.windows.win_template"]["dest"]
    assert task["triggers"] == [{"type": "boot"}]
    assert written["when"] == started["when"] == "vagrant_box_windows_retry_setup | bool"
    # It removes its own task, so the names have to agree.
    assert f"Unregister-ScheduledTask -TaskName {task['name']} " in render("Watch-FirstBoot.ps1")
    # At a start that finds WinRM on, it would remove itself before Sysprep.
    names = list(tasks)
    assert names.index("Keep WinRM and OpenSSH off until each VM is set up") < names.index(started["name"])
    assert names.index(started["name"]) < names.index("Generalise Windows and shut it down")


def test_the_first_boot_watcher_reads_the_account_from_the_answers():
    script = render("Watch-FirstBoot.ps1", vagrant_box_windows_password="s3cret")
    assert "s3cret" not in script
    answers = next(
        task["ansible.windows.win_template"]["dest"]
        for task in yaml.safe_load((ROOT / "tasks" / "first_boot.yml").read_text())
        if task.get("ansible.windows.win_template", {}).get("src") == "unattend.xml.j2"
    )
    assert f"'{answers}'" in script


def test_the_keys_are_vagrants_well_known_ones():
    lines = (ROOT / "files" / "vagrant.pub").read_text().splitlines()
    assert [line.split()[0] for line in lines] == ["ssh-ed25519", "ssh-rsa"]
    assert all(line.endswith("vagrant insecure public key") for line in lines)


def test_every_variable_is_specified_with_the_same_default():
    spec = yaml.safe_load((ROOT / "meta" / "argument_specs.yml").read_text())["argument_specs"]["main"]["options"]
    given = defaults()
    assert spec.keys() == given.keys()
    for name, option in spec.items():
        if "default" in option:
            assert option["default"] == given[name], name
    readme = (ROOT / "README.md").read_text()
    assert [name for name in given if f"| `{name}` |" not in readme] == []
