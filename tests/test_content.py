from echoes_core.content import load_city_pack, resolve_pack_dir, validate_pack


def test_pilot_pack_valid():
    pack = load_city_pack("content/city-packs/pilot-city")
    errors = validate_pack(pack)
    assert errors == []
    assert len(pack["echoes"]) >= 5


def test_resolve_pack_dir_finds_default_pack():
    resolved = resolve_pack_dir()
    assert (resolved / "echoes.json").exists()
    assert (resolved / "locations.json").exists()


def test_resolve_pack_dir_honors_env_var(monkeypatch):
    monkeypatch.setenv("ECHOES_PACK", "content/city-packs/pilot-city")
    assert resolve_pack_dir().name == "pilot-city"


def test_example_custom_pack_valid():
    pack = load_city_pack("examples/custom-pack")
    assert validate_pack(pack) == []
    assert len(pack["echoes"]) == 1
    assert len(pack["locations"]) == 1


def test_resolve_pack_dir_honors_example_pack(monkeypatch):
    monkeypatch.setenv("ECHOES_PACK", "examples/custom-pack")
    assert resolve_pack_dir().name == "custom-pack"
