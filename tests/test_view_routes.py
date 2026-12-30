"""Tests for the split Chat/Editor views."""

import importlib
import json
import os
import sys

import pytest


@pytest.fixture()
def app_module(tmp_path, monkeypatch):
    """Import web_app with book_output redirected into a temporary directory."""
    monkeypatch.chdir(tmp_path)
    sys.modules.pop("web_app", None)
    module = importlib.import_module("web_app")
    yield module
    sys.modules.pop("web_app", None)


@pytest.fixture()
def client(app_module):
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def seed_book(tmp_path):
    write(tmp_path / "book_output/synopsis.txt", "A story about a lighthouse.")
    write(
        tmp_path / "book_output/world.json",
        json.dumps(
            {
                "sections": [
                    {
                        "id": "setting",
                        "title": "Setting",
                        "content": "A stormy coast.",
                        "include_in_context": True,
                    }
                ]
            }
        ),
    )
    write(
        tmp_path / "book_output/characters.json",
        json.dumps(
            {
                "characters": [
                    {
                        "id": "hero",
                        "name": "Mara",
                        "include_in_context": True,
                    }
                ]
            }
        ),
    )
    write(
        tmp_path / "book_output/outline.json",
        json.dumps(
            {
                "acts": [{"number": 1, "title": "Act One"}],
                "chapters": [
                    {
                        "number": 1,
                        "title": "The Light",
                        "title_local": None,
                        "act_number": 1,
                        "key_events": ["Mara arrives"],
                        "character_developments": None,
                        "setting": None,
                        "tone": None,
                    }
                ],
            }
        ),
    )
    write(
        tmp_path / "book_output/chapters.json",
        json.dumps(
            [
                {
                    "chapter_number": 1,
                    "title": "The Light",
                    "prompt": "Mara arrives at the lighthouse.",
                }
            ]
        ),
    )
    write(tmp_path / "book_output/chapters/chapter_1.txt", "The lantern flickered.")


@pytest.mark.parametrize(
    ("chat_url", "editor_url", "editor_marker"),
    [
        ("/synopsis", "/synopsis/editor", "synopsisEditor"),
        ("/world", "/world/editor", "worldSections"),
        ("/characters", "/characters/editor", "characterCards"),
        ("/outline", "/outline/editor", "outlineResultContainer"),
        ("/chapter_editor/1", "/chapter_editor/1/editor", "chapterEditsContainer"),
    ],
)
def test_chat_and_editor_views_are_separate(
    tmp_path, client, chat_url, editor_url, editor_marker
):
    seed_book(tmp_path)

    chat = client.get(chat_url)
    assert chat.status_code == 200
    chat_html = chat.get_data(as_text=True)
    assert 'class="chat-composer"' in chat_html
    assert editor_marker not in chat_html
    assert f'href="{editor_url}"' in chat_html
    assert 'active"><i class="bi bi-chat-left-text me-1"></i>Chat' in chat_html

    editor = client.get(editor_url)
    assert editor.status_code == 200
    editor_html = editor.get_data(as_text=True)
    assert 'class="chat-composer"' not in editor_html
    assert editor_marker in editor_html
    assert f'href="{chat_url}"' in editor_html
    assert 'active"><i class="bi bi-pencil-square me-1"></i>Editor' in editor_html


def test_subnav_only_appears_on_split_pages(client):
    home = client.get("/").get_data(as_text=True)
    assert "view-subnav" not in home


def test_editor_routes_enforce_prerequisites(client):
    assert client.get("/world/editor").status_code == 302
    assert client.get("/characters/editor").status_code == 302
    assert client.get("/outline/editor").status_code == 302


def test_chapter_editor_sidebar_preserves_editor_view(tmp_path, client):
    seed_book(tmp_path)
    html = client.get("/chapter_editor/1/editor").get_data(as_text=True)
    assert "/chapter_editor/1/editor?per_page=" in html
