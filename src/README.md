Funcionalidades extras- Pin de mensagens e Responder a uma mensagem.

RESPONDER A MENSAGENS-

Escolhi esta funcionalidade porque quando estamos num chat com várias mensagens de diferentes pessoas, as vezes queremos responder só a uma mensagem especifica e ao não respondermos so a uma mensagem pode não ficar claro a que mensagem nos estamos a referir ou a quem estamos a responder. Esta funcionalidade existe em diversas aplicações senão em todas as app de redes sociais e a acho que era uma boa adição a minha aplicação. Foi interessante implementar esta funcionalidade extra porque precisei de guardar na base de dados informação extra sobre cada mensagem, nomeadamente quem escreveu a mensagem original e o que disse, para que quando outros utilizadores entrem na sala consigam ver o contexto completo da conversa. Ficando a informação da respostas guardadas na base de dados encriptada, assim o histórico de respostas é preservado entre sessões e quando outros utilizadores entram na sala conseguem ver o contexto completo da conversa.

COMO FUNCIONA-

Cada mensagem tem um botão de resposta com um simbolo, quando clicamos neste aparece uma caixa azul com a pessoa que vamos responder a mensagem dela e depois é so responder que irá aparecer em cima da resposta que demos a mensagem original por cima. Esta informação de quem escreveu e o que escreveu fica guardada na base de dados para quando voltarmos a sala estar lá o histórico de respostas e mensagens.

INSTRUÇÕES DE UTILIZAÇÃO-

1. Clica-se no botao ↩️ na mensagem que queremos responder.
2. Aparece uma caixa azul em cima do campo de texto com o autor e o texto.
3. Escreve a mensagem e carrega para enviar.
4. Para cancelar, clica no ✕ na caixa azul.

Funcionalidade Extra 2- Fixar Mensagens(Pin)

PIN DE MENSAGENS-
Escolhi esta funcionalidade porque em salas de chat com muita conversa, há muitas mensagens importantes que se perdem no meio de tudo o resto. Por exemplo se alguém escrever uma informação importante no início da conversa, depois de muitas mensagens já não se consegue encontrar facilmente. Vi que em todas as aplicações de redes sociais(neste caso o discord) tinham esta funcionalidade de fazer pin a uma mensagem importante e ficar sempre guardado para nao perder e achei que fazia todo o sentido ter esta na minha aplicação de chat. Tecnicamente também foi interessante porque foi preciso guardar na base de dados o estado de cada mensagem, ou seja se está fixada ou não, e sincronizar isso em tempo real para todos os utilizadores da sala ao mesmo tempo.

COMO FUNCIONA-
Cada mensagem tem um botão de pin com um simbolo de pin e quando clicamos neste a mensagem fica com fundo laranja no chat em um painel no topo do chat com todas as mensagens fixadas a destacar das outras mensagens que não estao fixadas.
O estado de cada mensagem fica guardado na base de dados por isso ao entrar na sala as mensagens fixadas aparecem logo no topo. Para desfixar basta clicar denovo no botão para do pin e a mensagem volta ao normal e desaparece do painel.

INSTRUÇÕES DE UTILIZAÇÃO-
1. Clica no botão de pin  📌  na mensagem que queres fixar.
2. A mensagem fica fixada em um painel no topo do chat.
3. Todos os utilizadores da sala de chat veem o pin destacado em cima.
4. Para desfixar o pin basta voltar a clicar no botão de pin da mensagem e desaparece.
5. As mensagens quando não estão fixadas não aparece painel em cima do chat.

