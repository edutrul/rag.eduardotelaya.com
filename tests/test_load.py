from dataclasses import replace

from app.ingestion.blog import Post
from app.ingestion.load import find_changes, hash_post

POST = Post(title="Uno", url="/uno", language="es", published_at="2026-01-02", body="Texto")
OTHER = replace(POST, title="Dos", url="/dos")


def test_unchanged_posts_are_not_loaded_again():
    stored = {"/uno": hash_post(POST), "/dos": hash_post(OTHER)}
    assert find_changes([POST, OTHER], stored) == ([], set())


def test_new_posts_are_loaded():
    assert find_changes([POST, OTHER], {"/uno": hash_post(POST)}) == ([OTHER], set())


def test_edited_posts_replace_their_old_version():
    edited = replace(POST, body="Otro texto")
    assert find_changes([edited], {"/uno": hash_post(POST)}) == ([edited], {"/uno"})


def test_deleted_posts_are_removed():
    stored = {"/uno": hash_post(POST), "/dos": hash_post(OTHER)}
    assert find_changes([POST], stored) == ([], {"/dos"})
