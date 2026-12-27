from app.core.canonical import canonical_json, diploma_hash


def test_ordre_des_cles_sans_effet():
    assert diploma_hash({"a": 1, "b": 2}) == diploma_hash({"b": 2, "a": 1})


def test_une_modification_change_le_hash():
    base = {"degree": "Master", "name": "farah"}
    assert diploma_hash(base) != diploma_hash({**base, "degree": "Doctorat"})


def test_hash_a_64_caracteres_hex():
    h = diploma_hash({"x": "é"})
    assert len(h) == 64 and all(c in "0123456789abcdef" for c in h)


def test_json_compact_et_utf8():
    assert canonical_json({"b": "é", "a": 1}) == '{"a":1,"b":"é"}'


def test_vecteur_connu():
    # SHA-256 de '{"a":1}' calculé indépendamment
    assert diploma_hash({"a": 1}) == "015abd7f5cc57a2dd94b7590f04ad8084273905ee33ec5cebeae62276a97f862"