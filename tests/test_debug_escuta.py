"""Os clipes de falha da escuta ficam fora do repositório e não enchem o disco."""

import numpy as np

from voice.debug_escuta import MAX_ARQUIVOS, salvar_falha


def test_salvar_falha_guarda_wav_e_limita_arquivos(tmp_path) -> None:
    audio = np.full(160, 0.2, dtype=np.float32)
    caminhos = [salvar_falha(audio, 16000, pasta=tmp_path) for _ in range(MAX_ARQUIVOS + 2)]
    assert all(c is not None and c.exists() for c in caminhos[-MAX_ARQUIVOS:])
    assert len(list(tmp_path.glob("falha-*.wav"))) == MAX_ARQUIVOS


def test_salvar_falha_ignora_audio_vazio(tmp_path) -> None:
    assert salvar_falha(np.zeros(0, dtype=np.float32), 16000, pasta=tmp_path) is None
