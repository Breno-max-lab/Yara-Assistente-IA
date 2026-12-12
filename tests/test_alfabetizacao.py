from yara.alfabetizacao import acertou, carregar_trilha, textos_para_audio


def test_trilha_carrega():
    trilha = carregar_trilha()
    assert len(trilha) >= 5
    assert trilha[0].palavra_alvo == "ARARA"
    assert all(etapa.aceitas for etapa in trilha)


def test_acerto_generoso_com_acentos_e_frase():
    onca = next(e for e in carregar_trilha() if e.palavra_alvo == "ONÇA")
    assert acertou("Onça!", onca)
    assert acertou("eu falei onca pintada", onca)
    assert acertou("OVO", onca)  # mesma letra inicial, aceita na lista


def test_nao_aceita_palavra_dentro_de_outra():
    uva = next(e for e in carregar_trilha() if e.palavra_alvo == "UVA")
    assert not acertou("chuva", uva)
    assert not acertou("", uva)


def test_textos_para_audio_tem_tres_por_etapa_mais_final():
    trilha = carregar_trilha()
    textos = textos_para_audio(trilha)
    assert len(textos) == len(trilha) * 3 + 1
    assert textos[0] == trilha[0].fala_inicial
    assert "Arara" in textos[1]  # elogio cita a palavra
