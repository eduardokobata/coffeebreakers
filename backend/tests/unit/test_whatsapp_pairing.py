import pytest

from app.services import whatsapp_pairing as pairing


def test_normalizes_human_e164_phone_and_rejects_ambiguous_values():
    assert pairing.normalize_phone("+55 (91) 98888-7777") == "+5591988887777"
    with pytest.raises(pairing.PairingError):
        pairing.normalize_phone("91988887777")
    with pytest.raises(pairing.PairingError):
        pairing.normalize_phone("+55 contato")
