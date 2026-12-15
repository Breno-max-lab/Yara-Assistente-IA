# Testes de 14/12/2026 (notebook i5-12450H, 8 GB de RAM)

O notebook estava com pouca memória livre, então os tempos variam. Amostras pequenas: servem para escolher
os motores, não como resultado final.

## Reconhecimento de voz (gravações de pessoas reais)

20 frases de `google/fleurs` (pt_br) e palavras soltas de `MLCommons/ml_spoken_words` (pt).

| Motor | Palavras erradas nas frases | Tempo por frase |
|---|---|---|
| Vosk small-pt | 30% | 6,5 s |
| Whisper base (motor do app) | 14% | 2,4 s |
| Whisper base, volume baixo e pausas longas | 16% | 1,7 s |

| Palavras da alfabetização (Vosk com a lista da lição) | Aceitou certas | Aceitou erradas |
|---|---|---|
| Volume normal | 52 de 62 | 0 de 147 |
| Volume baixo e pausas longas | 51 de 62 | 0 de 147 |

A dica de vocabulário da região ("Curupira", "igarapé") está no app, mas não foi medida com vozes reais.

## Conhecimento geral (12 perguntas, uma rodada)

| Modelo | Acertos | Tempo médio |
|---|---|---|
| qwen2.5:1.5b | 9 de 12 | 3,2 s |
| qwen2.5:3b | 8 de 12 | 7,9 s |

O modelo maior não acertou mais. Os dois disseram que o boto é peixe. A melhora precisa vir de textos de apoio.
