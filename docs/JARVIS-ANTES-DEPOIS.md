# JARVIS: antes, depois do guia do Wagner, e o que ainda falta para o filme

Este texto descreve o assistente pessoal. O Home Assistant fica para depois. O alvo agora é o comportamento do JARVIS dos filmes: voz reconhecível, resposta rápida e funções de mordomo, em português, no seu PC.

## O que o filme faz, e o que isso exige aqui

No filme, o JARVIS:

- atende quando você fala, sem apertar tecla;
- responde em poucos instantes, com voz grave, calma e contínua;
- trata você com formalidade e ironia seca;
- sabe a hora, o estado da casa e o contexto da conversa;
- não some no meio da frase nem troca de personalidade.

Nada disso pede nuvem. Pede um ciclo curto: ouvir, entender, responder, falar. Cada etapa extra vira atraso.

## Como o JARVIS funcionava antes

O desenho fechado no `docs/GUIA-JARVIS.md` era este:

```
Enter (palmas depois) -> jarvis-casa escuta -> OpenJarvis / Ollama -> jarvis-casa fala
```

| Peça | Como estava |
| --- | --- |
| Cérebro | OpenJarvis no WSL, servidor só em `127.0.0.1:8000` |
| Modelo | `qwen3.5:4b`, com `qwen3.5:2b` se o principal atrasar |
| Escuta | faster-whisper, idioma `pt`, áudio só na memória |
| Voz | Kokoro `pm_santa`, velocidade 0,92, marcada como provisória |
| Ativação | Apertar Enter. As duas palmas ainda não existem (`clap/` está vazio) |
| Atalhos | Hora e data saem do relógio, sem modelo |
| Briefing | «Bom dia» lê o cache do dia ou gera o digest |
| Persona | `personas/jarvis-pt.md`: senhor, frases curtas, sem markdown |
| Casa | Extra futuro, com confirmação no que for crítico |
| Rede | Tudo local. Sem chave de nuvem no ambiente |

O guia original já avisava o limite do PC: Ryzen 7 5700X, 16 GB de RAM e GTX 1050 de 2 GB. A voz do filme nunca foi o Kokoro. O plano dizia «voz definitiva depois».

Na prática, uma pergunta comum já passava por várias esperas:

1. Enter, depois gravar até 1,5 s de silêncio.
2. Transcrever com Whisper `large-v3-turbo`.
3. Corrigir a frase; às vezes revisar no modelo leve, até 12 s.
4. Falar «Um momento, senhor» com a voz do Windows.
5. Esperar o OpenJarvis até 25 s, ou o Ollama até 45 s.
6. Só então sintetizar a resposta no Kokoro e tocar.

Hora e data eram o único caminho realmente rápido.

## O que o guia do Wagner propunha

O `JARVIS-STACK.md` é outro produto: um alto-falante da casa, centrado no Home Assistant.

```
hey jarvis -> Whisper -> HA Assist / Ollama -> Piper
```

Ele pedia GPU de 8 GB, Qwen3.6 35B ou Gemma 4 E4B, Piper no lugar do Kokoro, palavra `hey jarvis` e busca Brave ou Tavily. Comandos simples ficariam no próprio HA, sem passar pelo modelo.

Isso resolve bem «liga a luz». Não resolve o JARVIS do filme. Troca a persona, a voz e o cérebro pessoal por um pipeline de casa.

## Como funciona hoje, depois desse guia

O código na `main` misturou os dois. O assistente pessoal continua, e o loop ganhou um desvio para a casa:

```
Enter -> jarvis-casa escuta
  -> «bom dia» -> briefing do OpenJarvis
  -> luz, tomada, temperatura -> Home Assistant, se o token existir
  -> o resto -> OpenJarvis / Ollama
  -> Kokoro fala
```

O que **não** mudou, e é o que você está sentindo:

- a voz continua Kokoro `pm_santa`;
- a ativação continua Enter;
- o modelo continua `qwen3.5:4b`;
- o aviso «Um momento, senhor» continua antes da resposta;
- as palmas, o briefing completo e o Google continuam pendentes.

O que **mudou**:

- frase de luz ou temperatura tenta o Home Assistant primeiro;
- sem `JARVIS_HA_TOKEN`, essa frase não vai ao modelo: o JARVIS diz que falta o token;
- porta, fechadura, portão, garagem e alarme pedem «confirmo».

Ou seja: o guia do Wagner entrou como porta da casa. A voz, o tempo de resposta e as funções de mordomo ficaram no mesmo lugar de antes.

## Principais problemas, em relação ao filme

### 1. A voz não é a do JARVIS

`pm_santa` é uma voz Kokoro em português, aceita como provisória na Fase 6. Não é grave, não é o mordomo britânico do filme e ainda depende de aquecer o modelo, cerca de 20 s na abertura do loop. O plano B, voz do Windows, é ainda mais distante. Enquanto a voz não mudar, o resto pode até acertar e mesmo assim não soar como o filme.

### 2. Ele demora para responder

O atraso não é um único ponto. Soma-se:

| Etapa | O que acontece hoje |
| --- | --- |
| Fim da fala | Espera 1,5 s de silêncio antes de cortar a gravação |
| Escuta | Whisper `large-v3-turbo`; no guia antigo o alvo era `small` em menos de 3 s |
| Revisão | Frase suspeita pode ir ao modelo 2B por até 12 s |
| Aviso | Toda pergunta livre fala «Um momento, senhor» antes de pensar |
| Cérebro | OpenJarvis até 25 s; se falhar, Ollama até 45 s, depois o 2B até 120 s |
| Fala | Kokoro só começa depois do texto inteiro. Não há fala enquanto o modelo escreve |

No filme a resposta começa enquanto o contexto ainda está fresco. Aqui você espera o ciclo inteiro, e ainda ouve um aviso no meio.

### 3. As funções não são as do filme

O JARVIS de hoje conversa, diz hora e data, e tenta o «bom dia». Ainda faltam:

- briefing com Gmail, agenda, clima e notícias (Fase 4 e 5 incompletas);
- duas palmas ou escuta contínua (Fase 8);
- presença o dia todo, sem Enter;
- memória da conversa além das últimas 6 trocas;
- ações da casa de verdade, enquanto o HA não estiver ligado e validado.

Sem fonte real, a persona manda dizer que não dispõe da informação. Isso é correto e, ao mesmo tempo, deixa o assistente pobre perto do filme.

### 4. A ativação quebra a ilusão

Apertar Enter transforma o JARVIS em um programa de ditado. O filme atende pela voz. As palmas estavam no plano e não foram feitas. O `hey jarvis` do guia do Wagner também não está no loop atual.

### 5. O modelo local é pequeno para o papel

`qwen3.5:4b` cabe no PC e foi escolhido por teste. Para o filme, ele erra mais, demora mais e segura menos o tom de mordomo. Subir o modelo só vale depois de medir voz e latência: um modelo maior numa máquina apertada piora a espera.

### 6. O guia do Wagner puxou o foco para a casa

A casa é útil, e o seu próprio plano já a deixava para o extra. Colocá-la no meio do loop agora adiciona token, HA e confirmação, sem melhorar voz nem tempo de resposta. Por isso o HA fica para depois.

### 7. O hardware do guia antigo e o do guia novo não batem

O `GUIA-JARVIS.md` descreve GTX 1050 de 2 GB e 16 GB de RAM. O guia do Wagner assume 8 GB de VRAM. Enquanto a placa e a RAM atuais não forem medidas de novo, qualquer troca de voz ou de modelo pode piorar o atraso.

## O que atacar primeiro, se o alvo é o filme

Ordem sugerida, sem mexer no Home Assistant:

1. Medir, numa pergunta simples, o tempo de cada etapa: silêncio, Whisper, revisão, modelo, Kokoro.
2. Encurtar o ciclo: silêncio menor, Whisper mais leve se o `large-v3-turbo` estiver lento, sem revisão quando a frase já está clara, e sem o aviso falado quando a resposta vem rápido.
3. Trocar a voz provisória por uma voz local mais próxima do mordomo, ainda sem nuvem, e só então declarar a voz definitiva.
4. Tirar o Enter: palmas ou palavra de ativação, com o microfone pausado enquanto ele fala.
5. Completar as funções que o filme usa o tempo todo: hora já existe; briefing e contexto da casa vêm depois, com dado real.

O HA, o Piper e o Qwen 35B do guia do Wagner não entram nessa fila. Eles mudam o produto. O problema de hoje é outro: o JARVIS pessoal já existe, mas ainda fala, espera e atende como um protótipo.
