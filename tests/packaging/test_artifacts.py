import os
import shutil
import socket
import subprocess
import time
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any, NoReturn

import httpx
import pytest

from tests.support.fixtures import load_event

pytestmark = pytest.mark.packaging

_ROOT = Path(__file__).resolve().parents[2]
_DIST = _ROOT / "dist"
_LAMBDA_IMAGE = "public.ecr.aws/lambda/python:3.14"
_MODULES = ["identity", "person"]
# A cold start under QEMU (CI runs the arm64 image on x86) takes far longer than on arm64
_INVOKE_TIMEOUT_SECONDS = 120
# The runtime drops AWS_REGION passed with --env; boto3 reads AWS_DEFAULT_REGION
_AWS_ENVIRONMENT = {"AWS_DEFAULT_REGION": "eu-west-1", "AWS_ACCESS_KEY_ID": "test", "AWS_SECRET_ACCESS_KEY": "test"}


def _skip_or_fail(reason: str) -> NoReturn:
    # A deploy sets PACKAGING_REQUIRE=1: there a missing artifact or Docker fails instead of skipping
    if os.environ.get("PACKAGING_REQUIRE") == "1":
        pytest.fail(reason)
    pytest.skip(reason)


def _package(module: str) -> Path:
    package = _DIST / module / "package"
    if not package.is_dir():
        _skip_or_fail(f"dist/{module}/package is missing: run make package")
    return package


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port: int = sock.getsockname()[1]
    return port


def _wait_until_listening(base_url: str) -> None:
    deadline = time.monotonic() + 30
    while True:
        try:
            httpx.get(f"{base_url}/", timeout=5)
        except httpx.TransportError:
            if time.monotonic() > deadline:
                raise
            time.sleep(0.5)
        else:
            return


def _invoke(url: str, event: Mapping[str, Any]) -> dict[str, Any]:
    # Never retry: the emulator panics on a second invoke while the first is still running
    response: dict[str, Any] = httpx.post(url, json=event, timeout=_INVOKE_TIMEOUT_SECONDS).json()
    return response


def _python_files(root: Path) -> set[Path]:
    return {path.relative_to(root) for path in root.rglob("*.py")}


def _elf_machine(path: Path) -> int:
    with path.open("rb") as file:
        header = file.read(20)
    assert header[:4] == b"\x7fELF", f"{path.name} is not an ELF file"
    return int.from_bytes(header[18:20], "little")


def _start_runtime(module: str, handler: str, environment: Mapping[str, str]) -> Iterator[str]:
    package = _package(module)
    docker = shutil.which("docker")
    if docker is None or subprocess.run([docker, "info"], capture_output=True, check=False).returncode != 0:
        _skip_or_fail("Docker is not available: the Lambda runtime test needs it")
    port = _free_port()
    variables = [f"--env={name}={value}" for name, value in {**_AWS_ENVIRONMENT, **environment}.items()]
    container = subprocess.run(
        [
            docker,
            "run",
            "--detach",
            "--rm",
            "--platform=linux/arm64",
            f"--publish=127.0.0.1:{port}:8080",
            f"--volume={package}:/var/task:ro",
            *variables,
            _LAMBDA_IMAGE,
            handler,
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    base_url = f"http://127.0.0.1:{port}"
    try:
        _wait_until_listening(base_url)
        yield f"{base_url}/2015-03-31/functions/function/invocations"
    finally:
        subprocess.run([docker, "rm", "--force", container], capture_output=True, check=False)


@pytest.fixture
def identity_runtime() -> Iterator[str]:
    yield from _start_runtime(
        "identity",
        "modulith_core.identity.lambdas.create_identity_function.handler",
        {"IDENTITIES_TABLE_NAME": "identities", "USER_POOL_ID": "eu-west-1_Test"},
    )


@pytest.mark.parametrize("module", _MODULES)
def test_artifact_ships_only_its_module(module: str) -> None:
    package = _package(module)

    assert {path.name for path in (package / "modulith_core").iterdir()} == {module}
    assert not (package / "modulith_core" / "__init__.py").exists()
    assert _python_files(package / "modulith_core" / module) == _python_files(_ROOT / "modules" / module / "src" / "modulith_core" / module)


@pytest.mark.parametrize("module", _MODULES)
def test_artifact_has_no_build_or_test_dependencies(module: str) -> None:
    package = _package(module)
    assert (package / "aws_lambda_powertools").is_dir(), "no runtime dependencies: wrong directory?"

    shipped = {path.name for path in package.iterdir()}

    assert not shipped & {"aws_cdk", "constructs", "jsii", "pytest", "_pytest", "mypy", "ruff", "testcontainers", "mypy_boto3_dynamodb"}


@pytest.mark.parametrize("module", _MODULES)
def test_native_extensions_are_built_for_arm64(module: str) -> None:
    package = _package(module)
    extensions = list(package.rglob("*.so"))
    assert extensions, "no native extension found: the architecture check would be vacuous"

    machines = {str(path.relative_to(package)): _elf_machine(path) for path in extensions}

    assert set(machines.values()) == {183}, machines  # 183 = EM_AARCH64


@pytest.mark.parametrize("module", _MODULES)
def test_zipped_artifact_fits_a_direct_upload(module: str) -> None:
    _package(module)

    assert (_DIST / module / f"modulith_core_{module}.zip").stat().st_size < 50 * 1024 * 1024


@pytest.mark.parametrize("module", _MODULES)
def test_unzipped_artifact_fits_the_lambda_limit(module: str) -> None:
    unzipped = sum(path.stat().st_size for path in _package(module).rglob("*") if path.is_file())

    assert unzipped < 250 * 1024 * 1024


@pytest.fixture
def person_runtime() -> Iterator[str]:
    yield from _start_runtime("person", "modulith_core.person.lambdas.create_person_function.handler", {"PERSONS_TABLE_NAME": "persons"})


def test_create_identity_rejects_a_bad_payload_inside_the_lambda_runtime(identity_runtime: str) -> None:
    # Fails validation before any AWS call: proves the artifact imports and wires without a network
    event = load_event("packaging", "invoke_create_identity")
    del event["username"]

    response = _invoke(identity_runtime, event)

    assert response["errorType"] == "ValidationError"
    assert "username" in response["errorMessage"]


def test_create_person_rejects_a_bad_body_inside_the_lambda_runtime(person_runtime: str) -> None:
    # Answers 400 before any AWS call: proves the artifact imports and wires without a network
    event = load_event("packaging", "http_api_v2_create_person")
    event["body"] = "{}"

    response = _invoke(person_runtime, event)

    assert response["statusCode"] == 400
