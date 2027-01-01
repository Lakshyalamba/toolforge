import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path
from textwrap import dedent

import pytest

CLI_PYTHON = Path(os.environ.get("TOOLFORGE_TEST_PYTHON", sys.executable))
CLI = CLI_PYTHON.with_name("toolforge.exe" if os.name == "nt" else "toolforge")
CLI_TIMEOUT = 15

SERVER = """
from pathlib import Path
from toolforge import MCPServer

server = MCPServer("stdio-fixture")

@server.tool
def add(a: int, b: int) -> int:
    return a + b

@server.resource("config://fixture")
def settings() -> dict:
    return {"mode": "synthetic"}

@server.prompt(name="greet")
def greet(name: str):
    return f"Hello, {name}"

@server.on_startup
def start():
    Path("lifecycle.txt").write_text("started", encoding="utf-8")

@server.on_shutdown
def stop():
    with Path("lifecycle.txt").open("a", encoding="utf-8") as journal:
        journal.write("\\nstopped")
"""


def test_cli_launcher_starts_from_outside_checkout(tmp_path: Path) -> None:
    result = subprocess.run(
        [str(CLI), "--version"], capture_output=True, text=True, cwd=tmp_path, timeout=CLI_TIMEOUT
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip().startswith("toolforge ")
    assert not result.stderr


@pytest.mark.parametrize("version", ["2025-11-25", "2026-07-28"])
def test_stdio_lifecycle(tmp_path: Path, version: str) -> None:
    server = tmp_path / "server.py"
    server.write_text(dedent(SERVER), encoding="utf-8")
    asyncio.run(check_stdio(tmp_path, version))


async def check_stdio(tmp_path: Path, version: str) -> None:
    errors = tmp_path / "stderr.log"
    with errors.open("w", encoding="utf-8") as stderr:
        process = await asyncio.create_subprocess_exec(
            str(CLI),
            "run",
            "--file",
            "server.py",
            cwd=tmp_path,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=stderr,
        )

    assert process.stdin is not None and process.stdout is not None
    stdin, stdout = process.stdin, process.stdout
    actor = {"name": "stdio-fixture-client", "version": "1.0"}
    modern = version == "2026-07-28"
    metadata = {
        "io.modelcontextprotocol/protocolVersion": version,
        "io.modelcontextprotocol/clientInfo": actor,
        "io.modelcontextprotocol/clientCapabilities": {},
    }
    sequence = 0

    async def send(payload: dict) -> None:
        stdin.write((json.dumps({"jsonrpc": "2.0", **payload}) + "\n").encode())
        await asyncio.wait_for(stdin.drain(), timeout=CLI_TIMEOUT)

    async def request(method: str, **params) -> dict:
        nonlocal sequence
        sequence += 1
        if modern:
            params["_meta"] = metadata
        await send({"id": sequence, "method": method, "params": params})
        line = await asyncio.wait_for(stdout.readline(), timeout=CLI_TIMEOUT)
        assert line, errors.read_text(encoding="utf-8")
        response = json.loads(line)
        assert response["jsonrpc"] == "2.0"
        assert response["id"] == sequence
        assert "error" not in response, response
        return response["result"]

    try:
        if modern:
            identity = await request("server/discover")
            assert version in identity["supportedVersions"]
            assert (
                identity["_meta"]["io.modelcontextprotocol/serverInfo"]["name"] == "stdio-fixture"
            )
        else:
            identity = await request(
                "initialize", protocolVersion=version, clientInfo=actor, capabilities={}
            )
            assert identity["protocolVersion"] == version
            assert identity["serverInfo"]["name"] == "stdio-fixture"
            await send({"method": "notifications/initialized"})
        assert {"tools", "resources", "prompts"} <= identity["capabilities"].keys()

        listed = (await request("tools/list"))["tools"]
        assert [tool["name"] for tool in listed] == ["add"]
        assert listed[0]["inputSchema"]["properties"]["a"] == {"type": "integer"}
        addition = await request("tools/call", name="add", arguments={"a": 20, "b": 22})
        assert addition["content"][0]["text"] == "42"
        invalid = await request("tools/call", name="add", arguments={"a": 20})
        assert invalid["isError"] is True
        assert "missing required parameter" in invalid["content"][0]["text"]

        resources = await request("resources/list")
        assert [item["uri"] for item in resources["resources"]] == ["config://fixture"]
        resource = await request("resources/read", uri="config://fixture")
        assert json.loads(resource["contents"][0]["text"]) == {"mode": "synthetic"}

        prompts = await request("prompts/list")
        assert [item["name"] for item in prompts["prompts"]] == ["greet"]
        prompt = await request("prompts/get", name="greet", arguments={"name": "Alice"})
        assert prompt["messages"][0]["content"]["text"] == "Hello, Alice"

        stdin.close()
        assert await asyncio.wait_for(stdout.read(), timeout=CLI_TIMEOUT) == b""
        assert await asyncio.wait_for(process.wait(), timeout=CLI_TIMEOUT) == 0
        assert (tmp_path / "lifecycle.txt").read_text(encoding="utf-8").splitlines() == [
            "started",
            "stopped",
        ]
    finally:
        if process.returncode is None:
            process.kill()
            await asyncio.wait_for(process.wait(), timeout=CLI_TIMEOUT)
