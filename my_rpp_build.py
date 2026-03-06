#!/usr/bin/python3 -sE

# standard
import argparse
import json
import logging
import logging.handlers
import os
import re
import shlex
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Dict, List, Optional
from urllib.parse import urlparse

# third party but pre-installed on Ubuntu
import requests

ARTIFACTORY_URL = "https://common.artifactory.cc.bmwgroup.net/artifactory"
RPP_PACKAGES_TO_BE_INSTALLED = ["rpp-core", "rpp-sources-public"]
SUPPORTED_OS = ["noble"]
TIMEOUT = 30

logger = logging.getLogger(__name__)


# Common and public installation section


@dataclass
class AvailablePackage:
    name: str
    version: str
    url: str
    path: Path


class ArtifactoryFetcher:
    def __init__(self, uri: str):
        self._uri = uri

    def post_json(self, uri: str, data: Dict[str, str]) -> requests.Response:
        try:
            with requests.Session() as s:
                s.trust_env = False
                logger.debug("POST %s: %s", uri, json.dumps(data))
                response = s.post(f"{self._uri}/{uri}", json=data, timeout=TIMEOUT)
                response.raise_for_status()
                return response
        except requests.exceptions.RequestException as e:
            logger.error("Request post JSON failed. Reason: %s", e)
            return None

    def get(self, url: str, local_file: Path = None) -> requests.Response:
        try:
            with requests.Session() as s:
                s.trust_env = False
                logger.debug("GET %s", url)
                response = s.get(url, timeout=TIMEOUT)
                response.raise_for_status()
                if local_file:
                    local_file.parent.mkdir(parents=True, exist_ok=True)
                    local_file.touch(exist_ok=True)
                    local_file.write_bytes(response.content)
                return response
        except requests.exceptions.RequestException as e:
            logger.error("Request get failed. Reason: %s", e)
            return None


def run(cmd, **kwargs):
    assert isinstance(cmd, str), "cmd is not of instance string"
    assert "check" in kwargs, "Based on pylint W1510, check shall make clear the error-handling behaviour"
    if "shell" in kwargs:
        assert kwargs["shell"] is False, "shell shall not be True"
    # pylint: disable=W1510
    return subprocess.run(shlex.split(cmd), **kwargs)


# pylint: disable=inconsistent-return-statements
def get_build_information(version_codename: str, af: ArtifactoryFetcher) -> List[Dict[str, str]]:
    logger.info("")
    logger.info("Fetch RPP build information\n")
    pipeline = os.getenv("RPP_INSTALL_PIPELINE", "post")
    data = {
        "buildName": f"rpp-{version_codename}-public-{pipeline}",
        "buildNumber": os.getenv("RPP_INSTALL_VERSION", "LATEST"),
    }
    response = af.post_json("api/search/buildArtifacts", data=data)
    if not response:
        exit_with_error()
    try:
        response_json = response.json()
        if "results" not in response_json:
            logger.error("No results in build information found. Reason: %s", response_json)
            exit_with_error()
        logger.debug("build information: %s", json.dumps(response_json["results"]))
        return response_json["results"]
    except Exception as e:
        logger.error("No build information found. Reason: %s", e)
        exit_with_error()


def extract_pkg_name(file_name: str) -> Optional[str]:
    match = re.findall(r"(rpp-[\w-]+)_[\d]", file_name)
    if not match:
        return None
    return match[0]


def extract_pkg_version(file_name: str) -> Optional[str]:
    match = re.findall(r"_([\d.]+)_amd64.deb", file_name)
    if not match:
        return None
    return match[0]


def extract_file_from_url(url: str) -> str:
    path = urlparse(url).path
    return path.split("/")[-1]


def convert_build_information(
    build_information: List[Dict[str, str]], download_path: Path
) -> Dict[str, AvailablePackage]:
    packages = {}
    for result in build_information:
        if "downloadUri" not in result:
            continue
        url = result["downloadUri"]
        file = extract_file_from_url(url)
        pkg_name = extract_pkg_name(file)
        pkg_version = extract_pkg_version(file)
        if pkg_name and pkg_version:
            package = AvailablePackage(
                name=pkg_name,
                version=pkg_version,
                url=url,
                path=download_path / file,
            )
            packages[package.name] = package
    return packages


def download_packages(
    af: ArtifactoryFetcher, package_information: Dict[str, AvailablePackage], rpp_packages: List[str]
) -> List[Path]:
    to_be_installed = []
    for rpp_package in rpp_packages:
        available_package = package_information.get(rpp_package)
        if not available_package:
            logger.error("Package not found in build information: %s", rpp_package)
            exit_with_error()
        logger.info("Download %s", available_package.name)
        af.get(available_package.url, available_package.path)
        to_be_installed.append(available_package.path)
    return to_be_installed


def dpkg_install(deb_files: List[Path]):
    logger.info("")
    logger.info("Installing")
    pretty_deb_files = "\n".join([str(deb_file) for deb_file in deb_files])
    logger.info("%s", pretty_deb_files)
    logger.info("")
    if all(deb_file.is_file() for deb_file in deb_files):
        files = " ".join([str(deb_file) for deb_file in deb_files])
        run(f"/usr/bin/sudo /usr/bin/apt-get install --quiet --yes {files}", check=True)
    else:
        logger.error("File not found, could not install: %s", deb_files)
        exit_with_error()


def rpp_login():
    print("")
    print("'rpp-login' is executed to setup the system")
    print("Whenever your CodeCraft authentication changes, re-run: rpp-login")
    print("")
    run("rpp-login", check=True)
    print("")


def ask_yes_no():
    while True:
        yn = input("[yes|no]: ").lower()
        if yn in ("y", "yes"):
            print("")
            return True
        if yn in ("n", "no"):
            print("")
            return False
        logging.info("Please answer yes or no")


def exit_without_error():
    logger.info("")
    logger.info("Finished RPP installation")
    logger.info("")
    logger.info("You should reboot now. Some changes will only become permanent after a reboot.")
    logger.info("After the reboot you should verify your system setup with the command:")
    logger.info("  rpp-check")
    logger.info("")
    logger.info("Do you want to reboot now?")
    if ask_yes_no():
        run("sudo reboot", check=False)


def exit_with_error():
    logger.error("\nAborted RPP installation")
    sys.exit(1)


def show_splash_screen(message: str):
    if not message:
        print("No text for splash screen")
    line_length = 42
    logo = "(OO=[][]=OO)"

    logger.info("")
    logger.info("%s", logo.center(line_length, " "))
    logger.info("")
    logger.info("%s", message.center(line_length))
    logger.info("")


def detect_rpp_installation():
    return "rpp" in run('apt list --installed "rpp-*"', check=False, capture_output=True, text=True).stdout


def purge_rpp_installation():
    run('sudo apt-get purge --quiet --quiet --yes "rpp-*"', check=True)


def is_lidec():
    query_cmd = "dpkg-query --show --showformat='${db:Status-Status}\n' lidec-bootstrap"
    lidec_status = run(query_cmd, check=False, text=True, capture_output=True).stdout.strip()
    return lidec_status == "installed"


def test_lidec():
    if not is_lidec():
        logger.error("")
        logger.error(
            "The support of RPP on vanilla Ubuntu systems has been stopped since Lidec release 22.07, Lidec is required as reference system"
        )
        logger.error("More about Lidec at http://lidecinfo.bmwgroup.net")
        logger.error("More about Lidec as reference system at")
        logger.error(
            " https://common.artifactory.cc.bmwgroup.net/artifactory/rpp-generic/prd/noble/html/dev-guide/details.html#lidec-as-reference-system"
        )
        exit_with_error()


def test_sudo():
    try:
        # Disable localization by LANG=C to predict sudo output
        env = {**os.environ, "LANG": "C"}
        run("sudo --validate --non-interactive", env=env, check=True, capture_output=True)
    except subprocess.CalledProcessError as e:
        if e.returncode == 1 and e.stderr.decode().strip() == "sudo: a password is required":
            return

        logger.error("")
        logger.error("Installation stopped due to missing SUDO rights of your user")
        exit_with_error()


def test_rpp_installation():
    if detect_rpp_installation():
        logger.warning("RPP installation detected")
        logger.warning("Do you want to continue? This will purge current RPP installation.")
        purge = ask_yes_no()
        if not purge:
            exit_with_error()
        purge_rpp_installation()


def test_ubuntu(version_codename: str):
    if version_codename not in SUPPORTED_OS:
        logger.error("OS not supported: %s", version_codename)
        logger.error(
            "Further details see\n"
            " https://common.artifactory.cc.bmwgroup.net/artifactory/rpp-generic/prd/noble/html/user-guide/installation.html#general"
        )
        exit_with_error()


def get_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "-v",
        "--verbose",
        action="count",
        help="Enable verbose output",
    )
    return parser


def setup_ddad():
    logger.info("Start project specific installation for ddad\n")
    # Run update fetch package list installed by rpp-sources-public
    run("sudo apt-get update --quiet", check=True)
    run("sudo apt-get install --quiet --yes rpp-sources-ddad", check=True)
    run("sudo apt-get update --quiet", check=True)
    logger.info("")
    logger.info("Installing rpp-adp-full-dev")
    logger.info("")
    run("sudo apt-get install --quiet --yes rpp-adp-full-dev", check=True)
    logger.info("")
    # Avoid 2nd rpp-login execution only for setting the git user
    run("rpp-login --only git", check=True)
    configure_git()
    setup_esr_license()


def configure_git():
    logger.info("")
    logger.info("Setting up Git.")
    logger.info("")
    run("rpp-setup-git", check=True)


def setup_esr_license():
    logger.info("")
    logger.info("Installing ESR license")
    try:
        run("rpp-setup-esr-license", check=True)
    except subprocess.CalledProcessError:
        logger.error(
            "ESR license installation FAILED. Try to run 'rpp-setup-esr-license' manually to check why it failed."
        )
        logger.error(
            "Your system is in a usable state, but it might be that you can't compile bazel targets depending on that license."
        )
        logger.error(
            "In case of further questions check support section of https://common.artifactory.cc.bmwgroup.net/artifactory/rpp-generic/prd/noble/html/user-guide/support.html"
        )
    else:
        logger.info("Finished ESR license installation")


def configure_logging(verbose: int):
    logger.setLevel(logging.INFO)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(console_handler)
    # as we don't have syslog running in CI jobs docker
    # we have to check for this var and not use syslog
    # logging in CI
    if not os.getenv("CI"):
        syslog_handler = logging.handlers.SysLogHandler(address="/dev/log")
        syslog_handler.setFormatter(logging.Formatter("rpp-install: [%(levelname)-5.5s]  %(message)s"))
        syslog_handler.setLevel(logging.DEBUG)
        logger.addHandler(syslog_handler)
    if verbose:
        logger.setLevel(logging.DEBUG)


def main():
    parsed_arguments = get_parser().parse_args()
    configure_logging(parsed_arguments.verbose)
    show_splash_screen("Welcome to RPP installation")
    #test_lidec()
    test_sudo()
    version_codename = run("lsb_release --short --codename", check=True, capture_output=True, text=True).stdout.strip()
    test_ubuntu(version_codename)
    test_rpp_installation()
    af = ArtifactoryFetcher(ARTIFACTORY_URL)
    build_information = get_build_information(version_codename=version_codename, af=af)
    with TemporaryDirectory(prefix="rpp_pkgs_") as tmp_dir:
        package_information = convert_build_information(build_information, Path(tmp_dir))
        to_be_installed = download_packages(af, package_information, RPP_PACKAGES_TO_BE_INSTALLED)
        dpkg_install(to_be_installed)
    rpp_login()
    setup_ddad()
    exit_without_error()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        exit_with_error()


