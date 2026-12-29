import base64
import io
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from PIL import Image, ImageDraw
from tenacity import wait_none

import config
import main
from config import STANDIN, Settings
from generators import illustration_generator as ig
from generators.decoder_generator import decode, generate_decoder
from generators.gemini_client import GeminiClient, PermanentAPIError, TransientAPIError
from generators.maze_generator import generate_maze, reachable
from generators.prompt_builder import build_prompt
from generators.scene_generator import build_differences, build_hidden_objects
from generators.word_search_generator import find_all, generate_word_search
from rendering.card_renderer import build_puzzle, load_cards
from utils.cost_tracker import CostTracker, LimitReached
from utils.images import cut_out, prepare
from utils.manifest import Manifest
from validation import validators as v

CARDS = load_cards()
KEY = "test-key-SECRET-123"


@pytest.mark.parametrize("seed", range(25))
def test_maze_always_solvable(seed):
    m = generate_maze(8, 6, seed, (1, 0), (7, 5))
    assert len(reachable(m)) == 48 and m["solution"][0] == (1, 0) and m["solution"][-1] == (7, 5)


@pytest.mark.parametrize("word", ["FRIEND", "AWESOME", "KINDNESS", "HAPPY", "TEAMWORK", "YOU ROCK"])
def test_decoder_repeated_letters_and_spaces(word):
    syms = ["star", "moon", "rocket", "planet", "sun", "comet", "ufo", "bolt"]
    d = generate_decoder(word, syms, "", 3)
    assert decode(d) == word
    assert [c for _, c in d["key"]] == sorted(set(word) - {" "})


@pytest.mark.parametrize("words", [["SEA", "FISH", "WAVE"], ["STAR", "FUN", "KIND"], ["GOAL", "TEAM", "WIN"], ["JUMP", "FUN", "POND"]])
def test_word_search_each_word_once(words):
    z = generate_word_search(words, 6, 1)
    assert all(len(find_all(z["grid"], w)) == 1 for w in words)


def test_bad_scene_data_is_refused():
    p = lambda x, a, b: {"kind": "star", "x": x, "y": 50, "r": 10, "a": a, "b": b}
    with pytest.raises(ValueError):
        build_differences([p(20, "x", None)], 2)
    with pytest.raises(ValueError):
        build_differences([p(20, "x", None), p(25, "x", None)], 2)
    with pytest.raises(ValueError):
        build_hidden_objects([{"x": .99, "y": .5, "r": 8}], 1, 200, 100)


@pytest.mark.parametrize("card", CARDS, ids=lambda c: c["id"])
def test_card_puzzle_and_layout(card):
    art = STANDIN / f"card_{card['id']}.png"
    assert v.check_puzzle(card, art) == []
    assert v.check_layout(card, art) == []


def test_checker_catches_wrong_answers(monkeypatch):
    """The checks must fail when the stored answer is wrong."""
    hidden, diff, maze = (next(c for c in CARDS if c["type"] == t) for t in ("hidden", "difference", "maze"))
    real = build_puzzle

    def broken(card):
        z = real(card)
        if card["type"] == "maze":
            z["solution"] = z["solution"][:-1]
        elif card["type"] == "difference":
            z["solution"] = z["solution"][:-1]
        elif card["type"] == "hidden":
            z["objects"][0] = {**z["objects"][0], "r": 0.5}
        return z
    monkeypatch.setattr(v, "build_puzzle", broken)
    for c in (hidden, diff, maze):
        assert v.check_puzzle(c, STANDIN / f"card_{c['id']}.png")


def test_prompts_have_every_part():
    for c in CARDS:
        p = build_prompt(c["art"])
        for word in ("Character:", "Facial expression:", "Pose:", "Costume", "Colour palette:", "Lighting:", "Composition:",
                     "Background:", "Print:", "Do not include:", "watermarks"):
            assert word in p


def test_white_background_is_removed_but_eyes_stay(tmp_path):
    im = Image.new("RGB", (900, 900), "white")
    d = ImageDraw.Draw(im)
    d.ellipse((200, 200, 700, 700), fill="#3dcf8e")
    d.ellipse((400, 400, 480, 480), fill="white")
    a = cut_out(im).getchannel("A")
    assert a.getpixel((5, 5)) == 0 and a.getpixel((440, 440)) == 255 and a.getpixel((300, 450)) == 255


# ---- Gemini client: real SDK talking to a pretend server on this computer ----

@pytest.fixture
def server(monkeypatch, tmp_path):
    state = {"calls": [], "replies": []}
    im = Image.new("RGB", (1200, 1200), "white")
    ImageDraw.Draw(im).ellipse((150, 150, 1050, 1050), fill="#3dcf8e", outline="#203354", width=20)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=95)
    good = {"id": "x", "object": "interaction", "status": "completed", "model": "m", "created": "2026-01-01T00:00:00Z",
            "updated": "2026-01-01T00:00:00Z",
            "steps": [{"type": "model_output", "content": [{"type": "image", "mime_type": "image/jpeg",
                                                            "data": base64.b64encode(b.getvalue()).decode()}]}],
            "usage": {"total_tokens": 1700}}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            state["calls"].append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            code, msg = state["replies"].pop(0) if state["replies"] else (200, "")
            out = json.dumps(good if code == 200 else {"error": {"code": code, "message": msg, "status": "X"}}).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

        def log_message(self, *a):
            pass
    srv = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    monkeypatch.setattr(ig, "GENERATED", tmp_path / "gen")
    monkeypatch.setattr(ig, "ROOT", tmp_path)
    monkeypatch.setattr("utils.manifest.ROOT", tmp_path)
    state["s"] = Settings(api_key=KEY)
    state["client"] = lambda: GeminiClient(state["s"], f"http://127.0.0.1:{srv.server_port}", wait_none())
    state["manifest"] = Manifest(tmp_path / "m.json")
    state["tracker"] = lambda: CostTracker(state["s"], tmp_path / "use.jsonl")
    state["run"] = lambda cards, **k: ig.generate_art(cards, state["s"], state["manifest"], state["tracker"](), state["client"](), log=lambda *_: None, **k)
    yield state
    srv.shutdown()


def test_picture_is_made_once_then_reused(server):
    assert server["run"](CARDS[:2]) == []
    assert len(server["calls"]) == 2
    c = server["calls"][0]
    assert c["model"] == "gemini-nano-banana-2.1" and c["response_format"]["image_size"] == "2K"
    assert server["run"](CARDS[:2]) == [] and len(server["calls"]) == 2
    item = server["manifest"].get("01")
    assert item["source"] == "gemini" and item["attempts"] == 1 and item["usage"]["total_tokens"] == 1700
    f = server["manifest"].generated_file("01")
    assert prepare(f, "cutout", 104, 104)[1] >= 300
    from rendering.pdf_renderer import new_pdf, draw_card
    c = new_pdf("_test.pdf", (280, 371), "t")
    assert draw_card(c, CARDS[0], build_puzzle(CARDS[0]), f, 0, 371, 280).art   # a Gemini photo also fits on the card


def test_compare_sheet(server, tmp_path, monkeypatch):
    from rendering import pdf_renderer as pr
    monkeypatch.setattr(pr, "DEMO", tmp_path)
    server["run"](CARDS)
    pairs = {c["id"]: (STANDIN / f"card_{c['id']}.png", server["manifest"].generated_file(c["id"])) for c in CARDS}
    pairs["27"] = (pairs["27"][0], None)
    im = Image.open(tmp_path / pr.compare_sheet(CARDS, pairs))
    im.resize((1500, round(1500 * im.height / im.width))).save("/tmp/cmp.png") if config.ROOT.as_posix().startswith("/home/claude") else None
    assert im.width > 3500 and not list(tmp_path.glob("_compare*"))


def test_limits_stop_spending(server):
    server["s"].max_images = 2
    assert server["run"](CARDS) == ["13", "22", "27"] and len(server["calls"]) == 2
    assert server["run"](CARDS) == ["13", "22", "27"] and len(server["calls"]) == 2   # still blocked after restart
    server["s"].max_images, server["s"].max_cost = 99, .12
    with pytest.raises(LimitReached):
        server["tracker"]().check_image_allowed()


def test_busy_server_is_retried_but_bad_key_is_not(server):
    server["replies"] += [(503, "busy"), (500, "oops")]
    assert server["run"](CARDS[:1]) == [] and len(server["calls"]) == 3
    server["calls"].clear()
    server["replies"] += [(400, f"API key not valid {KEY}")]
    assert server["run"](CARDS[1:]) == ["07", "13", "22", "27"]
    assert len(server["calls"]) == 1
    assert KEY not in json.dumps(server["manifest"].items)


def test_no_billing_is_not_retried(server):
    server["replies"] += [(429, "Quota exceeded, limit: 0, check your plan and billing")]
    with pytest.raises(PermanentAPIError):
        server["client"]().generate_image("x", "1:1")
    assert len(server["calls"]) == 1


def test_gives_up_after_max_retries(server):
    server["replies"] += [(503, "busy")] * 9
    with pytest.raises(TransientAPIError):
        server["client"]().generate_image("x", "1:1")
    assert len(server["calls"]) == 3


def test_new_picture_only_when_asked(server):
    server["run"](CARDS[:1])
    old = server["manifest"].generated_file("01")
    server["run"](CARDS[:1], regenerate=True)
    assert len(server["calls"]) == 2 and old.is_file() and server["manifest"].generated_file("01") != old


# ---- settings and command line ----

def test_placeholder_key_is_not_a_key(monkeypatch):
    monkeypatch.setattr(config, "env_files", lambda: [])
    monkeypatch.setenv("GEMINI_API_KEY", "your_actual_gemini_api_key")
    assert not config.load_settings().has_key


def test_key_is_never_shown(monkeypatch, capsys):
    monkeypatch.setenv("GEMINI_API_KEY", KEY)
    main.main(["--check-config"])
    assert KEY not in capsys.readouterr().out and KEY not in repr(config.load_settings())


@pytest.mark.parametrize("cmd", ["--generate-all", "--free-sample", "--marketing"])
def test_full_product_is_locked(cmd, monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(main, "APPROVAL", tmp_path / "none.json")
    assert main.main([cmd]) == 2
    assert "locked" in capsys.readouterr().out


def test_catalogue_has_36_cards():
    cards = json.loads((config.DATA / "cards.json").read_text(encoding="utf-8"))["cards"]
    assert [c["id"] for c in cards] == [f"{i:02d}" for i in range(1, 37)]


def test_from_name_is_shared_by_every_card(tmp_path, monkeypatch):
    import pymupdf
    from rendering import pdf_renderer as pr
    monkeypatch.setattr(pr, "DEMO", tmp_path)
    name = pr.printable(CARDS, {c["id"]: STANDIN / f"card_{c['id']}.png" for c in CARDS}, "A4")
    with pymupdf.open(tmp_path / name) as d:
        boxes = [w for p in d for w in p.widgets()]
        assert [w.field_name for w in boxes].count("From") == 5
        parents = {d.xref_get_key(w.xref, "Parent")[1] for w in boxes if w.field_name == "From"}
        assert len(parents) == 1 and parents != {"null"}
