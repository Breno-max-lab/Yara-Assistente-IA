# 📴 Yara offline

É o mesmo app, com motores que rodam no próprio aparelho. Com `YARA_MODO=offline`, as chaves da
nuvem (Groq, Supabase, Gemini) são ignoradas.

| Função | Online | Offline |
|---|---|---|
| Responder | Groq | Ollama (`qwen2.5:1.5b`) |
| Ouvir frases | Whisper | Whisper base, no aparelho |
| Ouvir palavras soltas (alfabetização) | Whisper | Vosk, com a lista de palavras da lição |
| Falar | Edge-TTS | Piper (`pt_BR-faber`) |
| Guardar dados | Supabase | pasta `data/local` |

## Instalar (uma vez, com internet)

1. Instale o [Ollama](https://ollama.com) e rode `ollama pull qwen2.5:1.5b`.
2. Rode `pip install -r requirements-offline.txt`.
3. Na pasta `.yara/modelos`, dentro da sua pasta de usuário, coloque:
   - `faster-whisper-base/`, de <https://huggingface.co/Systran/faster-whisper-base>
   - `vosk-model-small-pt-0.3/`, de <https://alphacephei.com/vosk/models>
   - `pt_BR-faber-medium.onnx` e `pt_BR-faber-medium.onnx.json`, de
     <https://huggingface.co/rhasspy/piper-voices/tree/main/pt/pt_BR/faber/medium>

## Abrir

No Windows, dê dois cliques em `offline/iniciar.bat`.

## Como a Yara responde sem internet

Nos testes (`benchmark/`), os modelos pequenos inventaram orientações perigosas de saúde. Por isso:

1. **Saúde com resposta pronta:** a Yara mostra o texto de `data/seed/respostas_saude.json`, sem IA.
2. **Saúde sem resposta pronta:** mostra o trecho da cartilha ou manda procurar o posto. A IA não escreve.
3. **Fichas aprovadas:** quando a pergunta bate com uma ficha de `data/seed/fichas.json`, a Yara lê o texto dela, sem IA.
4. **Outros assuntos:** a IA responde, usando as fichas, as cartilhas e os vídeos como apoio. O texto
   original fica disponível para conferir. Sem texto de apoio, a própria resposta avisa que pode estar errada.

> ⚠️ Os textos de saúde foram resumidos de páginas oficiais, mas **ainda não foram revisados por um
> profissional de saúde**. Isso precisa ser feito antes do uso nas comunidades.

## Mudar as fichas

Edite os textos em `offline/fichas/escrever.py` e rode `python offline/fichas/escrever.py`. Isso refaz o
`fichas.json` e o Word de revisão (guarde antes uma cópia do Word, se já tiver anotações). As 10 fichas de
saúde ficam desligadas (`"aprovado": false`) até a revisão de um profissional.

## Limites atuais

- A IA pequena erra fatos: no teste, inverteu o caminho dos rios voadores e disse que o boto é peixe. A ficha 14 corrige o caso do boto, e as capitais do Brasil
  são resposta fixa (`data/seed/capitais.json`).
- O reconhecimento de voz ainda erra cerca de 1 palavra em 7 nas frases e recusa algumas palavras certas na
  alfabetização (veja `benchmark/resultados`).
- Os vídeos do YouTube não abrem sem internet. Arquivos `.mp4` autorizados pelos autores podem ficar em
  `.yara/videos/ID_DO_YOUTUBE.mp4`.
- A voz Piper é masculina.
- Só foi testada em notebook. Falta medir no aparelho final.
- Cartilhas enviadas pelo site ficam no Supabase. Na versão offline, envie de novo pela Área do Professor.
