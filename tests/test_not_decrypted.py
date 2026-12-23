"""A Joplin that holds notes it hasn't decrypted yet (#116 to #121).

Its API then gives a note an empty title and text, or, when it already held the note,
the old title over an empty text. Neither may pass for a note somebody emptied.
"""

import hashlib
import logging
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import respx
from fakes import FakeEmbedder, FakeJoplin, FakeVectorIndex
from fastmcp import Client
from fastmcp.exceptions import ToolError
from second_brain_core import env as core_env

from second_brain_joplin import cli
from second_brain_joplin.background import sync_forever
from second_brain_joplin.changes import refuse_kind
from second_brain_joplin.config import Settings
from second_brain_joplin.context import AppContext
from second_brain_joplin.errors import (
    NOT_DECRYPTED_MESSAGE,
    NOTEBOOK_FILTER_MESSAGE,
    NotebookFilterError,
    NotebooksNotDecryptedError,
)
from second_brain_joplin.joplin_client import JoplinClient
from second_brain_joplin.scope import check_at_startup
from second_brain_joplin.semantic.service import SemanticSearchService
from second_brain_joplin.server import create_server, notes_not_decrypted
from second_brain_joplin.tools.write import NOT_SYNCING_MESSAGE

EMPTY_SHA = hashlib.sha256(b"").hexdigest()
FILTERS = ("SBJ_NOTEBOOKS", "SBJ_EXCLUDE_NOTEBOOKS", "SBJ_WRITE_NOTEBOOKS", "SBJ_EDIT_NOTEBOOKS")


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for name in (*FILTERS, "SBJ_REPLACE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("SBJ_UNDO_DIR", str(tmp_path / "undo"))
    monkeypatch.setattr(core_env, "load_dotenv", lambda *a, **k: False)


@pytest.fixture
def joplin() -> Iterator[FakeJoplin]:
    """Work: Plan (decrypted), New (never seen decrypted), Held (stale title). Private: one."""
    with respx.mock:
        fake = FakeJoplin()
        work = fake.notebook("Work")
        private = fake.notebook("Private")
        recent = 4_000_000_000_000  # inside any number of days
        fake.ids = {
            "work": work,
            "private": private,
            "plan": fake.note("Plan", "apple plan", work, recent),
            "new": fake.note("New", "apple new", work, recent),
            "held": fake.note("Held", "apple held", work, recent),
            "secret": fake.note("Secret", "apple secret", private, recent),
        }
        fake.encrypt(fake.ids["new"])
        fake.encrypt(fake.ids["held"], held=True)
        fake.encrypt(fake.ids["secret"])
        fake.install()
        yield fake


async def call(tool: str, **args: Any) -> dict[str, Any]:
    async with Client(create_server()) as client:
        result = await client.call_tool(tool, args)
    content = result.structured_content
    assert isinstance(content, dict)
    return content


async def refusal(tool: str, **args: Any) -> str:
    with pytest.raises(ToolError) as raised:
        await call(tool, **args)
    return str(raised.value)


# -- reading (#116) -------------------------------------------------------------------


@pytest.mark.parametrize("which", ["new", "held"])
async def test_read_refuses_a_note_not_yet_decrypted(joplin: FakeJoplin, which: str) -> None:
    assert await refusal("joplin_read", note_id=joplin.ids[which]) == NOT_DECRYPTED_MESSAGE
    joplin.decrypt(joplin.ids[which])
    assert (await call("joplin_read", note_id=joplin.ids[which]))["body"] == f"apple {which}"


async def test_the_refusal_has_a_name_in_the_audit_line(
    joplin: FakeJoplin, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger="second_brain_joplin.audit")
    await refusal("joplin_read", note_id=joplin.ids["held"])
    assert "outcome=error:JoplinNotDecryptedError" in caplog.text


async def test_read_notes_lists_them_apart_and_reads_the_rest(joplin: FakeJoplin) -> None:
    ids = joplin.ids
    result = await call(
        "joplin_read_notes", note_ids=[ids["new"], ids["plan"], "f" * 32, ids["held"]]
    )
    assert [n["title"] for n in result["notes"]] == ["Plan"]
    assert result["not_decrypted"] == [ids["new"], ids["held"]]
    assert result["not_found"] == ["f" * 32]


async def test_a_hidden_note_not_decrypted_reads_as_missing(
    joplin: FakeJoplin, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SBJ_EXCLUDE_NOTEBOOKS", joplin.ids["private"])
    assert "was not found" in await refusal("joplin_read", note_id=joplin.ids["secret"])
    result = await call("joplin_read_notes", note_ids=[joplin.ids["secret"]])
    assert (result["not_found"], result["not_decrypted"]) == ([joplin.ids["secret"]], [])


# -- listings and search (#117) --------------------------------------------------------


@pytest.mark.parametrize(
    ("tool", "args", "key"),
    [
        ("joplin_recent", {}, "result"),
        ("joplin_list_notes", {"notebook": "Work"}, "notes"),
        ("joplin_search", {"query": "apple"}, "result"),
        ("joplin_search", {"query": "Held"}, "result"),
        ("joplin_search", {"query": "apple notebook:nothing"}, "result"),
    ],
)
async def test_listings_leave_them_out_and_count_them(
    joplin: FakeJoplin,
    monkeypatch: pytest.MonkeyPatch,
    tool: str,
    args: dict[str, Any],
    key: str,
) -> None:
    monkeypatch.setenv("SBJ_EXCLUDE_NOTEBOOKS", joplin.ids["private"])
    shown = await call(tool, **args)
    assert {n["title"] for n in shown[key]} <= {"Plan"}
    assert shown["not_decrypted"] == 2  # never the hidden one
    for which in ("new", "held"):
        joplin.decrypt(joplin.ids[which])
    assert (await call(tool, **args))["not_decrypted"] == 0


async def test_list_notes_total_does_not_count_them(joplin: FakeJoplin) -> None:
    listing = await call("joplin_list_notes", notebook="Work")
    assert (listing["total"], listing["not_decrypted"]) == (1, 2)


async def test_overview_leaves_out_notebooks_without_a_readable_name(joplin: FakeJoplin) -> None:
    under = joplin.notebook("Under", parent=joplin.ids["work"])
    joplin.encrypt(joplin.ids["work"])
    joplin.encrypt(joplin.ids["private"], held=True)
    tree = await call("joplin_overview")
    assert [n["id"] for n in tree["result"]] == [under]
    assert tree["not_decrypted"] == 2


async def test_counting_none_takes_one_request(joplin: FakeJoplin) -> None:
    for which in ("new", "held", "secret"):
        joplin.decrypt(joplin.ids[which])
    for n in range(250):
        joplin.note(f"n{n}", "text", joplin.ids["work"])
    before = joplin.count("/notes")
    client = JoplinClient(Settings.from_env())
    try:
        assert await client.count_not_decrypted(max_pages=20) == 0
    finally:
        await client.aclose()
    assert joplin.count("/notes") == before + 1


# -- notebook settings (#118) ------------------------------------------------------------


@pytest.mark.parametrize("variable", FILTERS)
async def test_a_title_that_may_not_be_decrypted_yet_says_so(
    joplin: FakeJoplin, monkeypatch: pytest.MonkeyPatch, variable: str
) -> None:
    monkeypatch.setenv(variable, "Work")
    joplin.encrypt(joplin.ids["work"])
    calls: dict[str, tuple[str, dict[str, Any]]] = {
        "SBJ_WRITE_NOTEBOOKS": (
            "joplin_create_note",
            {"title": "T", "body": "b", "notebook": "Work"},
        ),
        "SBJ_EDIT_NOTEBOOKS": (
            "joplin_edit_note",
            {
                "note_id": joplin.ids["plan"],
                "title": "Plan",
                "expected_sha256": EMPTY_SHA,
                "append": {"text": "x"},
            },
        ),
    }
    tool, args = calls.get(variable, ("joplin_recent", {}))
    said = await refusal(tool, **args)
    assert said == NotebooksNotDecryptedError.MESSAGE
    assert "Work" not in said  # a title the operator may want hidden
    joplin.decrypt(joplin.ids["work"])
    monkeypatch.setenv(variable, "Wrok")
    assert await refusal(tool, **args) == NOTEBOOK_FILTER_MESSAGE


async def test_settings_by_id_work_on_notebooks_not_decrypted(
    joplin: FakeJoplin, monkeypatch: pytest.MonkeyPatch
) -> None:
    joplin.encrypt(joplin.ids["work"])
    monkeypatch.setenv("SBJ_NOTEBOOKS", joplin.ids["work"])
    assert [n["title"] for n in (await call("joplin_recent"))["result"]] == ["Plan"]
    monkeypatch.setenv("SBJ_NOTEBOOKS", "e" * 32)  # no such id is a mistake either way
    assert await refusal("joplin_recent") == NOTEBOOK_FILTER_MESSAGE


async def test_the_server_starts_while_the_titles_are_not_decrypted(
    joplin: FakeJoplin, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("SBJ_NOTEBOOKS", "Work")
    joplin.encrypt(joplin.ids["work"])
    caplog.set_level(logging.WARNING, logger="second_brain_joplin.scope")
    await check_at_startup(Settings.from_env())
    assert "haven't been decrypted yet" in caplog.text
    joplin.decrypt(joplin.ids["work"])
    monkeypatch.setenv("SBJ_NOTEBOOKS", "Wrok")
    with pytest.raises(NotebookFilterError):
        await check_at_startup(Settings.from_env())


def test_the_notebooks_command_marks_them() -> None:
    folders = [
        {"id": "a" * 32, "title": "", "parent_id": "", "encryption_applied": 1},
        {"id": "b" * 32, "title": "Old", "parent_id": "", "encryption_applied": 1},
        {"id": "c" * 32, "title": "Work", "parent_id": "", "encryption_applied": 0},
    ]
    lines = cli.notebook_lines(folders, [], None)
    assert [line.split("a" * 32)[-1].split("b" * 32)[-1].split("c" * 32)[-1] for line in lines] == [
        "  [not decrypted yet] (0)",
        "  Old [not decrypted yet] (0)",
        "  Work (0)",
    ]


# -- the index, the log and /healthz (#119, #121) ------------------------------------------


def service(client: JoplinClient) -> SemanticSearchService:
    return SemanticSearchService(client, FakeEmbedder(), FakeVectorIndex(), Settings.from_env())


async def test_reindex_counts_them_until_they_decrypt(
    joplin: FakeJoplin, monkeypatch: pytest.MonkeyPatch
) -> None:
    held = joplin.ids["held"]
    joplin.decrypt(held)
    async with Client(create_server()) as client:
        shared = service(JoplinClient(Settings.from_env()))
        monkeypatch.setattr(AppContext, "semantic", lambda self: shared)

        async def reindex() -> tuple[int, int, int]:
            done = (await client.call_tool("joplin_reindex", {})).structured_content
            assert done is not None
            return done["added"], done["updated"], done["not_decrypted"]

        assert await reindex() == (2, 0, 2)
        joplin.encrypt(held, held=True)
        joplin.notes[held]["updated_time"] += 1  # changed on another device
        assert await reindex() == (0, 0, 3)
        assert held not in {hit.id for hit in await shared.search("apple held")}  # dropped
        joplin.decrypt(held)
        assert await reindex() == (1, 0, 2)
        assert held in {hit.id for hit in await shared.search("apple held")}  # and back


async def test_the_background_sync_logs_the_count(
    joplin: FakeJoplin, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    client = JoplinClient(Settings.from_env())
    app = AppContext(client=client, settings=Settings.from_env())
    shared = service(client)
    monkeypatch.setattr(app, "semantic", lambda: shared)

    class Stop(Exception):
        pass

    async def stop(_seconds: float) -> None:
        raise Stop

    monkeypatch.setattr("second_brain_joplin.background.asyncio.sleep", stop)
    caplog.set_level(logging.INFO, logger="second_brain_joplin.background")
    with pytest.raises(Stop):
        await sync_forever(app, 60)
    await client.aclose()
    assert "not_decrypted=3" in caplog.text


async def test_healthz_counts_them_whatever_the_filter(
    joplin: FakeJoplin, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SBJ_NOTEBOOKS", joplin.ids["private"])
    assert await notes_not_decrypted() == 3
    for n in range(150):
        joplin.encrypt(joplin.note(f"n{n}", "text", joplin.ids["work"]))
    before = joplin.count("/notes")
    assert await notes_not_decrypted() == 100  # one page: the route is open to anyone
    assert joplin.count("/notes") == before + 1


# -- writing (#120, #121) --------------------------------------------------------------------


@pytest.mark.parametrize("many", [False, True])
async def test_create_warns_while_joplin_cannot_sync_it(
    joplin: FakeJoplin, monkeypatch: pytest.MonkeyPatch, many: bool
) -> None:
    monkeypatch.setenv("SBJ_WRITE_NOTEBOOKS", joplin.ids["work"])
    monkeypatch.setenv("SBJ_CREATE_NOTES_MAX", "5")

    async def create(title: str) -> dict[str, Any]:
        note = {"title": title, "body": "b", "notebook": joplin.ids["work"]}
        if many:
            return await call("joplin_create_notes", notes=[note])
        return await call("joplin_create_note", **note)

    assert (await create("One"))["warning"] == NOT_SYNCING_MESSAGE
    assert "One" in {n["title"] for n in joplin.notes.values()}  # saved all the same
    for which in ("new", "held", "secret"):
        joplin.decrypt(joplin.ids[which])
    assert (await create("Two"))["warning"] is None


async def test_a_warning_that_cannot_be_checked_is_not_a_failure(
    joplin: FakeJoplin, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SBJ_WRITE_NOTEBOOKS", joplin.ids["work"])
    joplin.down_after_post = True
    made = await call("joplin_create_note", title="T", body="b", notebook=joplin.ids["work"])
    assert made["id"] in joplin.notes and made["warning"] is None


@pytest.mark.parametrize(
    ("tool", "change"),
    [("joplin_edit_note", {"append": {"text": "x"}}), ("joplin_replace_note", {"body": "x"})],
)
async def test_no_change_to_a_stale_title_even_with_the_empty_checksum(
    joplin: FakeJoplin, monkeypatch: pytest.MonkeyPatch, tool: str, change: dict[str, Any]
) -> None:
    monkeypatch.setenv("SBJ_EDIT_NOTEBOOKS", joplin.ids["work"])
    monkeypatch.setenv("SBJ_REPLACE", "true")
    said = await refusal(
        tool, note_id=joplin.ids["held"], title="Held", expected_sha256=EMPTY_SHA, **change
    )
    assert "decrypted" in said
    assert joplin.puts == []


def test_refuse_kind_catches_the_stale_title_by_itself(joplin: FakeJoplin) -> None:
    """The second check: restore reads a note without the first one (scope.visible_note)."""
    with pytest.raises(ToolError, match="decrypted"):
        refuse_kind(joplin.notes[joplin.ids["held"]])
