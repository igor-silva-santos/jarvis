# Expansao do JARVIS para agente autonomo

## Objetivo e prioridades

O JARVIS deve entender pedidos naturais, escolher ferramentas, executar acoes reais e confirmar o resultado. Ordem de expansao: PC e programas; agenda, email e tarefas; conversa e pesquisa; casa por ultimo.

## O que ja foi implementado

- **Microfone:** compara os dispositivos de entrada disponiveis ao iniciar e escolhe usando nivel do sinal. A Fifine, indice 36, e a configuracao anterior conhecida. Uma medicao de ruido nao prova qual entrada entende melhor a fala; a validacao final precisa usar voz real.
- **Reconhecimento:** Whisper `medium`, com fallback automatico para `small` se nao carregar.
- **Escuta:** grava quando detecta fala e volta a escutar sem esperar Enter. Ctrl+C encerra.
- **Ollama:** consulta a API local, inicia o servico quando preciso, informa a versao do servidor e prepara o modelo configurado se estiver ausente.
- **Nuvem:** OpenRouter gratuito e tentado primeiro; NVIDIA e alternativa quando ha chave. Se a nuvem falhar ou nao estiver configurada, Ollama e a reserva. O modelo na nuvem tambem recebe as ferramentas permitidas.
- **Fala:** respostas rapidas locais continuam sem esperar o modelo. Para consultas demoradas, o JARVIS diz uma confirmacao falada. Cada resposta mostra tempo de escuta, IA, voz e total.
- **Ferramentas:** aplicativos, pesquisa, midia, clima, relogio, Home Assistant e consulta da faixa ativa do Windows. Acoes sensiveis da casa mantem confirmacao.

## Latencia

O alvo de menos de um segundo deve significar comecar a falar uma confirmacao ou resposta simples. Nao e possivel garantir que uma resposta complexa completa termine em menos de um segundo: o total depende do reconhecimento, da rede, do modelo e do tamanho da resposta. O terminal mostra tempos reais por turno para medir isso na maquina do usuario. Os resultados anteriores do benchmark local registraram cerca de 32 segundos para respostas de modelos, portanto o requisito de resposta completa abaixo de um segundo ainda nao foi atendido.

## Nuven gratuita

OpenRouter oferece modelos com preco zero, mas requer uma chave de API da conta e aplica limites de uso. O programa detecta a chave no ambiente sem mostra-la. Sem chave valida, a nuvem nao pode ser iniciada pelo JARVIS e ele usa Ollama. [Modelos gratuitos e limites atuais do OpenRouter](https://openrouter.ai/collections/free-models).

## O que falta validar

1. Com fala no computador real, comparar microfones por clipping, volume e transcricao e manter a melhor entrada.
2. Medir os tempos de reconhecimento e de inicio/fim da fala com frases reais em portugues paulista; corrigir falsos cortes e palavras confundidas usando esses exemplos.
3. Validar OpenRouter, suas ferramentas e o fallback Ollama com servicos ativos.
4. Integrar agenda, email e tarefas com autenticacao apropriada, mantendo confirmacao antes de enviar ou alterar dados.

Este ambiente de desenvolvimento nao tem acesso ao microfone do usuario nem ao servidor Ollama local. Os testes simulados passam, mas a validacao acustica e de latencia real ainda precisa ser observada na maquina onde o JARVIS roda.
