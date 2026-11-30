from research import extras


def test_extras_round_trip(tmp_path):
    path = tmp_path / "x.extras"
    cap = {"nguyễn": -0.123456789012345, "hoà": -2.5}
    extras.write(path, cap, -1.3862943611198906, ["Có công mài sắt, có ngày nên kim."], 4, ["Hà Nội", "Huế"])
    got_cap, default, sayings, k, names = extras.read(path)
    assert got_cap == cap
    assert default == -1.3862943611198906
    # Sayings are stored as runs; one-word names are dropped, as research.names never matches them.
    assert sayings == ["có công mài sắt", "có ngày nên kim"]
    assert k == 4
    assert names == ["hà nội"]
