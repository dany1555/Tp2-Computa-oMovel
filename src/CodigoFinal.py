from dataclasses import dataclass
import sqlite3
import json
import uuid
import os
import base64  # base64 converte ficheiros em texto para guardar na base de dados
import flet as ft
from cryptography.fernet import Fernet  # Fernet é a biblioteca que encripta e desencripta texto

REACTION_EMOJIS = ["👍", "❤️", "😂", "😮", "😢", "👏"]


# ─────────────────────────────────────────────
#  ENCRIPTAÇÃO
# ─────────────────────────────────────────────

def carregar_chave():
    if not os.path.exists("chave.key"):
        chave = Fernet.generate_key()
        with open("chave.key", "wb") as f:
            f.write(chave)
    else:
        with open("chave.key", "rb") as f:
            chave = f.read()
    return Fernet(chave)

CHAVE_ENCRIPTACAO = carregar_chave()

def encriptar(texto):
    if texto is None:
        return None
    return CHAVE_ENCRIPTACAO.encrypt(texto.encode()).decode()

def desencriptar(texto_encriptado):
    if texto_encriptado is None:
        return None
    return CHAVE_ENCRIPTACAO.decrypt(texto_encriptado.encode()).decode()


# ─────────────────────────────────────────────
#  BASE DE DADOS
# ─────────────────────────────────────────────

def ligar_bd():
    return sqlite3.connect("chat.db")

def criar_tabelas():
    ligacao = ligar_bd()
    ligacao.execute("""
        CREATE TABLE IF NOT EXISTS mensagens (
            id               TEXT PRIMARY KEY,
            autor            TEXT NOT NULL,
            texto            TEXT,
            tipo             TEXT NOT NULL,
            sala             TEXT,
            destinatario     TEXT,
            reactions        TEXT DEFAULT '{}',
            nome_ficheiro    TEXT,
            dados_ficheiro   TEXT,
            resposta_a_id    TEXT,
            resposta_a_autor TEXT,
            resposta_a_texto TEXT,
            fixada           INTEGER DEFAULT 0
        )
    """)
    ligacao.commit()
    ligacao.close()

criar_tabelas()


# ─────────────────────────────────────────────
#  FUNÇÕES DE BASE DE DADOS
# ─────────────────────────────────────────────

def guardar_mensagem(id, autor, texto, tipo, sala, destinatario,
                     nome_ficheiro=None, dados_ficheiro=None,
                     resposta_a_id=None, resposta_a_autor=None, resposta_a_texto=None):
    ligacao = ligar_bd()
    ligacao.execute(
        """INSERT INTO mensagens
           (id, autor, texto, tipo, sala, destinatario, reactions,
            nome_ficheiro, dados_ficheiro, resposta_a_id, resposta_a_autor, resposta_a_texto, fixada)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)""",
        (id, autor, encriptar(texto), tipo, sala, destinatario, "{}",
         nome_ficheiro, dados_ficheiro, resposta_a_id, resposta_a_autor, resposta_a_texto)
    )
    ligacao.commit()
    ligacao.close()

def ler_mensagens_sala(sala):
    ligacao = ligar_bd()
    linhas = ligacao.execute(
        """SELECT id, autor, texto, tipo, sala, destinatario, reactions,
                  nome_ficheiro, dados_ficheiro, resposta_a_id, resposta_a_autor, resposta_a_texto, fixada
           FROM mensagens
           WHERE sala = ? AND (destinatario IS NULL OR destinatario = '')""",
        (sala,)
    ).fetchall()  # fetchall() busca todos os resultados da base de dados
    ligacao.close()
    return linhas

def atualizar_texto_mensagem(msg_id, novo_texto):
    ligacao = ligar_bd()
    ligacao.execute(
        "UPDATE mensagens SET texto = ? WHERE id = ?",
        (encriptar(novo_texto), msg_id)
    )
    ligacao.commit()
    ligacao.close()

def atualizar_reactions_mensagem(msg_id, reactions_dict):
    ligacao = ligar_bd()
    ligacao.execute(
        "UPDATE mensagens SET reactions = ? WHERE id = ?",
        (json.dumps(reactions_dict, ensure_ascii=False), msg_id)
    )
    ligacao.commit()
    ligacao.close()

def atualizar_fixada_mensagem(msg_id, fixada):
    # fixada = 1 para fixar, 0 para desafixar
    ligacao = ligar_bd()
    ligacao.execute(
        "UPDATE mensagens SET fixada = ? WHERE id = ?",
        (fixada, msg_id)
    )
    ligacao.commit()
    ligacao.close()

def apagar_mensagem_bd(msg_id):
    ligacao = ligar_bd()
    ligacao.execute("DELETE FROM mensagens WHERE id = ?", (msg_id,))
    ligacao.commit()
    ligacao.close()


# ─────────────────────────────────────────────
#  ABRIR FICHEIRO
# ─────────────────────────────────────────────

def abrir_ficheiro(nome_ficheiro, dados_ficheiro):
    pasta_downloads = os.path.join(os.path.expanduser("~"), "Downloads")
    caminho_ficheiro = os.path.join(pasta_downloads, nome_ficheiro)

    dados_bytes = base64.b64decode(dados_ficheiro)
    with open(caminho_ficheiro, "wb") as f:
        f.write(dados_bytes)

    print(f"Ficheiro guardado em: {caminho_ficheiro}")

    try:
        os.startfile(caminho_ficheiro)
    except Exception:
        pass


# ─────────────────────────────────────────────
#  MODELO DE DADOS
# ─────────────────────────────────────────────

@dataclass
class Message:
    id: str | None
    user_name: str
    text: str | None
    message_type: str
    # tipos: chat_message | private_message | file_message | file_message_private
    #        edit_message | delete_message | reaction_message
    #        iniciar_resposta | pin_message
    room_id: str | None
    destinatario: str | None = None
    emoji: str | None = None        # usado nos eventos de reação pelo pubsub
    reactor: str | None = None      # usado nos eventos de reação pelo pubsub
    nome_ficheiro: str | None = None
    dados_ficheiro: str | None = None  # ficheiro em base64
    resposta_a_id: str | None = None
    resposta_a_autor: str | None = None
    resposta_a_texto: str | None = None
    fixada: bool = False


# ─────────────────────────────────────────────
#  BOLHA DE MENSAGEM
# ─────────────────────────────────────────────

@ft.control
class ChatMessage(ft.Row):

    def __init__(self, message: Message, reactions=None):
        super().__init__()
        self.message = message
        self.reactions = reactions or {}
        self.vertical_alignment = ft.CrossAxisAlignment.START

        self.avatar = ft.CircleAvatar(
            content=ft.Text(message.user_name[:1].upper()),
            color=ft.Colors.WHITE,
            bgcolor=self.pick_color(message.user_name),
        )

        self.name_text = ft.Text(message.user_name, weight=ft.FontWeight.BOLD)
        self.body_text = ft.Text(message.text or "", selectable=True)

        self.btn_react = ft.IconButton(ft.Icons.ADD_REACTION_OUTLINED, icon_size=14,
                                       tooltip="Reagir", on_click=self.toggle_picker)
        self.btn_reply = ft.IconButton(ft.Icons.REPLY, icon_size=14,
                                       tooltip="Responder", on_click=self.iniciar_resposta)
        self.btn_pin   = ft.IconButton(ft.Icons.PUSH_PIN, icon_size=14,
                                       tooltip="Fixar mensagem", on_click=self.toggle_pin)
        self.btn_edit  = ft.IconButton(ft.Icons.EDIT, icon_size=14,
                                       tooltip="Editar", on_click=self.start_edit, visible=False)
        self.btn_del   = ft.IconButton(ft.Icons.DELETE, icon_size=14,
                                       tooltip="Apagar", on_click=self.do_delete, visible=False)

        emoji_buttons = []
        for em in REACTION_EMOJIS:
            btn = ft.Container(
                content=ft.Text(em, size=18),
                padding=4,
                border_radius=6,
                on_click=lambda e, em=em: self.send_reaction(em),
            )
            emoji_buttons.append(btn)

        self.emoji_picker = ft.Row(controls=emoji_buttons, visible=False, spacing=2)
        self.chips_row    = ft.Row([], spacing=4, wrap=True)
        self.action_row   = ft.Row(
            [self.btn_react, self.btn_reply, self.btn_pin, self.btn_edit, self.btn_del],
            spacing=2,
        )

        # Caixa de citação — aparece quando a mensagem é uma resposta a outra
        self.caixa_citacao = self.criar_caixa_citacao(message)

        # Elemento visual do ficheiro
        self.elemento_ficheiro = self.criar_elemento_ficheiro(message)

        self.content_col = ft.Column(
            tight=True,
            spacing=4,
            controls=[
                self.name_text,          # índice 0
                self.caixa_citacao,      # índice 1
                self.body_text,          # índice 2
                self.action_row,         # índice 3
                self.emoji_picker,       # índice 4
                self.chips_row,          # índice 5
                self.elemento_ficheiro,  # índice 6
            ],
        )

        # Se a mensagem está fixada, destaca com fundo diferente
        self.bgcolor = ft.Colors.AMBER_900 if message.fixada else None
        self.controls = [self.avatar, self.content_col]

    def criar_caixa_citacao(self, mensagem):
        if not mensagem.resposta_a_autor or not mensagem.resposta_a_texto:
            return ft.Container()

        return ft.Container(
            content=ft.Column(
                tight=True,
                spacing=2,
                controls=[
                    ft.Text(mensagem.resposta_a_autor, size=11, weight=ft.FontWeight.BOLD,
                            color=ft.Colors.BLUE_300),
                    ft.Text(mensagem.resposta_a_texto, size=11, color=ft.Colors.GREY_400,
                            max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
                ],
            ),
            padding=ft.Padding(8, 4, 8, 4),
            border_radius=5,
            bgcolor=ft.Colors.GREY_800,
            border=ft.Border(left=ft.BorderSide(3, ft.Colors.BLUE_400)),
        )

    def criar_elemento_ficheiro(self, mensagem):
        if not mensagem.nome_ficheiro or not mensagem.dados_ficheiro:
            return ft.Container()

        extensao = mensagem.nome_ficheiro.split(".")[-1].lower()
        extensoes_de_imagem = ["png", "jpg", "jpeg", "gif", "webp", "bmp"]

        if extensao in extensoes_de_imagem:
            return ft.Image(
                src=f"data:image/{extensao};base64,{mensagem.dados_ficheiro}",
                width=300,
            )
        else:
            def abrir(e):
                abrir_ficheiro(mensagem.nome_ficheiro, mensagem.dados_ficheiro)

            return ft.Button(
                content=ft.Text(f"Abrir: {mensagem.nome_ficheiro}"),
                on_click=abrir,
            )

    def did_mount(self):
        current_user = self.page.session.store.get("user_name")
        sou_o_autor = current_user == self.message.user_name
        self.btn_edit.visible = sou_o_autor
        self.btn_del.visible  = sou_o_autor
        # Atualiza o ícone do pin conforme o estado atual
        self.btn_pin.icon = ft.Icons.PUSH_PIN if not self.message.fixada else ft.Icons.PUSH_PIN_OUTLINED
        self.rebuild_chips()
        self.update()

    def pick_color(self, name):
        colors = [ft.Colors.BLUE, ft.Colors.RED, ft.Colors.GREEN, ft.Colors.ORANGE,
                  ft.Colors.PURPLE, ft.Colors.TEAL, ft.Colors.PINK, ft.Colors.INDIGO]
        return colors[hash(name) % len(colors)]

    # ── Responder ────────────────────────────

    def iniciar_resposta(self, e):
        # Chama diretamente a função da app sem passar pelo pubsub
        # (a resposta só deve aparecer para quem clicou, não para todos)
        func = self.page.session.store.get("func_iniciar_resposta")
        if func:
            func(self.message)

    # ── Pin ───────────────────────────────────

    def toggle_pin(self, e):
        # Alterna entre fixar e desafixar a mensagem
        nova_fixada = not self.message.fixada
        self.page.pubsub.send_all(Message(
            id=self.message.id,
            user_name=self.message.user_name,
            text=self.message.text,
            message_type="pin_message",
            room_id=self.message.room_id,
            fixada=nova_fixada,
        ))

    def aplicar_pin(self, fixada: bool):
        # Atualiza o visual da mensagem quando é fixada ou desafixada
        self.message.fixada = fixada
        self.bgcolor = ft.Colors.AMBER_900 if fixada else None
        self.btn_pin.icon = ft.Icons.PUSH_PIN_OUTLINED if fixada else ft.Icons.PUSH_PIN
        self.btn_pin.tooltip = "Desafixar mensagem" if fixada else "Fixar mensagem"
        self.update()

    # ── Reações ──────────────────────────────

    def rebuild_chips(self):
        current_user = self.page.session.store.get("user_name")
        self.chips_row.controls.clear()

        for emoji in self.reactions:
            quem_reagiu = self.reactions[emoji]
            if len(quem_reagiu) == 0:
                continue

            eu_reagi = current_user in quem_reagiu

            chip = ft.Container(
                content=ft.Row(
                    [ft.Text(emoji, size=13), ft.Text(str(len(quem_reagiu)), size=11)],
                    spacing=2,
                    tight=True,
                ),
                padding=ft.Padding(5, 2, 5, 2),
                border_radius=10,
                bgcolor=ft.Colors.BLUE_700 if eu_reagi else ft.Colors.GREY_800,
                border=ft.Border.all(1, ft.Colors.BLUE_300 if eu_reagi else ft.Colors.GREY_600),
                tooltip=", ".join(quem_reagiu),
                on_click=lambda e, em=emoji: self.send_reaction(em),
            )
            self.chips_row.controls.append(chip)

    def toggle_picker(self, e):
        self.emoji_picker.visible = not self.emoji_picker.visible
        self.update()

    def send_reaction(self, emoji):
        current_user = self.page.session.store.get("user_name")
        print(f"Reacao: {current_user} reagiu com {emoji} a uma mensagem de {self.message.user_name}")
        self.emoji_picker.visible = False
        self.page.pubsub.send_all(Message(
            id=self.message.id,
            user_name=self.message.user_name,
            text=None,
            message_type="reaction_message",
            room_id=self.message.room_id,
            destinatario=self.message.destinatario,
            emoji=emoji,
            reactor=current_user,
        ))

    def apply_reaction(self, emoji, reactor):
        if emoji not in self.reactions:
            self.reactions[emoji] = []

        quem_reagiu = self.reactions[emoji]

        if reactor in quem_reagiu:
            quem_reagiu.remove(reactor)
        else:
            quem_reagiu.append(reactor)

        if len(quem_reagiu) == 0:
            del self.reactions[emoji]

        self.rebuild_chips()
        self.update()

    # ── Editar ───────────────────────────────

    def start_edit(self, e):
        edit_field = ft.TextField(value=self.body_text.value, autofocus=True)
        self.content_col.controls[2] = edit_field
        self.content_col.controls[3] = ft.Row([
            ft.IconButton(ft.Icons.CHECK, icon_size=14, on_click=lambda e: self.finish_edit(edit_field)),
            ft.IconButton(ft.Icons.CLOSE, icon_size=14, on_click=self.cancel_edit),
        ])
        self.update()

    def cancel_edit(self, e):
        self.content_col.controls[2] = self.body_text
        self.content_col.controls[3] = self.action_row
        self.update()

    def finish_edit(self, edit_field):
        new_text = edit_field.value.strip()
        if not new_text:
            return self.cancel_edit(None)
        print(f"Editou: {self.message.user_name} editou uma mensagem")
        self.body_text.value = new_text
        self.content_col.controls[2] = self.body_text
        self.content_col.controls[3] = self.action_row
        self.update()
        self.page.pubsub.send_all(Message(
            id=self.message.id,
            user_name=self.message.user_name,
            text=new_text,
            message_type="edit_message",
            room_id=self.message.room_id,
            destinatario=self.message.destinatario,
        ))

    # ── Apagar ───────────────────────────────

    def do_delete(self, e):
        print(f"Apagou: {self.message.user_name} apagou uma mensagem")
        self.visible = False
        self.update()
        self.page.pubsub.send_all(Message(
            id=self.message.id,
            user_name=self.message.user_name,
            text=None,
            message_type="delete_message",
            room_id=self.message.room_id,
            destinatario=self.message.destinatario,
        ))


# ─────────────────────────────────────────────
#  APP PRINCIPAL
# ─────────────────────────────────────────────

def main(page: ft.Page):
    page.title = "Flet Chat"
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH

    current_room = None
    current_user = None
    private_dest = None
    mensagem_a_responder = None  # guarda a mensagem à qual estamos a responder

    # ── Sidebar de utilizadores ───────────────

    def refresh_user_list():
        user_list.controls.clear()
        if not current_room:
            return

        users = set()
        for linha in ler_mensagens_sala(current_room):
            users.add(linha[1])
        if current_user:
            users.add(current_user)

        for user in sorted(users):
            if not user:
                continue
            esta_selecionado = private_dest == user
            item = ft.Container(
                content=ft.Row([
                    ft.CircleAvatar(
                        content=ft.Text(user[:1].upper()),
                        color=ft.Colors.WHITE,
                        bgcolor=ft.Colors.BLUE,
                        radius=18,
                    ),
                    ft.Text(user, size=12, color=ft.Colors.WHITE),
                ], spacing=5),
                padding=5,
                border_radius=5,
                bgcolor=ft.Colors.BLUE_500 if esta_selecionado else ft.Colors.GREY_900,
                on_click=lambda e, u=user: select_private_user(u),
            )
            user_list.controls.append(item)

        page.update()

    def select_private_user(user):
        nonlocal private_dest
        if private_dest == user:
            private_dest = None
            message_field.hint_text = "Escreve uma mensagem..."
        else:
            private_dest = user
            message_field.hint_text = f"Mensagem privada para {user}..."
        refresh_user_list()
        page.update()

    def toggle_sidebar(e):
        sidebar.visible = not sidebar.visible
        if sidebar.visible:
            refresh_user_list()
        page.update()

    # ── Painel de mensagens fixadas ───────────

    def atualizar_painel_fixadas():
        # Reconstrói o painel com todas as mensagens fixadas da sala
        painel_fixadas_lista.controls.clear()
        for ctrl in chat_list.controls:
            if isinstance(ctrl, ChatMessage) and ctrl.message.fixada:
                painel_fixadas_lista.controls.append(
                    ft.Container(
                        content=ft.Row([
                            ft.Icon(ft.Icons.PUSH_PIN_OUTLINED, size=12, color=ft.Colors.AMBER_300),
                            ft.Text(
                                f"{ctrl.message.user_name}: {ctrl.message.text or '[ficheiro]'}",
                                size=11,
                                color=ft.Colors.WHITE,
                                max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                                expand=True,
                            ),
                        ], spacing=5),
                        padding=ft.Padding(8, 4, 8, 4),
                        border_radius=5,
                        bgcolor=ft.Colors.AMBER_900,
                        margin=ft.Margin(0, 2, 0, 2),
                    )
                )
        painel_fixadas.visible = len(painel_fixadas_lista.controls) > 0
        painel_fixadas.update()

    # ── Entrar na sala ────────────────────────

    def join_chat(e):
        nonlocal current_room, current_user

        if not name_field.value:
            name_field.error_text = "Obrigatorio"
            name_field.update()
            return
        if not room_field.value:
            room_field.error_text = "Obrigatorio"
            room_field.update()
            return

        current_user = name_field.value
        current_room = room_field.value

        page.session.store.set("user_name", current_user)
        page.session.store.set("room_id", current_room)

        print(f"Entrou: {current_user} entrou na sala '{current_room}'")
        login_dialog.open = False
        message_field.prefix = ft.Text(f"{current_user}: ")
        room_label.value = f"Sala: {current_room}"
        header.visible = True

        load_room_messages()
        page.update()

    # ── Enviar mensagem de texto ──────────────

    async def send_message(e):
        nonlocal mensagem_a_responder

        if not message_field.value or not current_room or not current_user:
            return

        if private_dest:
            tipo_de_mensagem = "private_message"
        else:
            tipo_de_mensagem = "chat_message"

        print(f"Enviou: {current_user} enviou mensagem")

        resposta_id    = mensagem_a_responder.id        if mensagem_a_responder else None
        resposta_autor = mensagem_a_responder.user_name if mensagem_a_responder else None
        resposta_texto = mensagem_a_responder.text      if mensagem_a_responder else None

        page.pubsub.send_all(Message(
            id=str(uuid.uuid4()),
            user_name=current_user,
            text=message_field.value,
            message_type=tipo_de_mensagem,
            room_id=current_room,
            destinatario=private_dest,
            resposta_a_id=resposta_id,
            resposta_a_autor=resposta_autor,
            resposta_a_texto=resposta_texto,
        ))

        # Limpar resposta e campo de texto
        mensagem_a_responder = None
        caixa_resposta_ativa.visible = False
        caixa_resposta_ativa.update()
        message_field.value = ""
        await message_field.focus()

    # ── Enviar ficheiro ───────────────────────

    def enviar_ficheiro(e):
        caminho = campo_caminho_ficheiro.value.strip()
        caminho = caminho.strip('"')
        caminho = caminho.replace("\\", "/")

        print(f"A tentar enviar: '{caminho}'")
        if not caminho:
            return
        if not current_room or not current_user:
            return
        if not os.path.exists(caminho):
            campo_caminho_ficheiro.error_text = "Ficheiro nao encontrado!"
            campo_caminho_ficheiro.update()
            return

        nome = os.path.basename(caminho)
        print(f"Ficheiro: {current_user} esta a enviar '{nome}'")

        with open(caminho, "rb") as f:
            dados_bytes = f.read()
        dados_base64 = base64.b64encode(dados_bytes).decode()

        if private_dest:
            tipo_de_mensagem = "file_message_private"
        else:
            tipo_de_mensagem = "file_message"

        page.pubsub.send_all(Message(
            id=str(uuid.uuid4()),
            user_name=current_user,
            text=None,
            message_type=tipo_de_mensagem,
            room_id=current_room,
            destinatario=private_dest,
            nome_ficheiro=nome,
            dados_ficheiro=dados_base64,
        ))

        campo_caminho_ficheiro.value = ""
        campo_caminho_ficheiro.error_text = None
        campo_caminho_ficheiro.update()

    # ── Cancelar resposta ─────────────────────

    def cancelar_resposta(e):
        nonlocal mensagem_a_responder
        mensagem_a_responder = None
        caixa_resposta_ativa.visible = False
        caixa_resposta_ativa.update()

    def func_iniciar_resposta(msg):
        nonlocal mensagem_a_responder
        mensagem_a_responder = msg
        caixa_resposta_ativa.content = ft.Row([
            ft.Column(
                tight=True,
                spacing=2,
                controls=[
                    ft.Text(f"A responder a {msg.user_name}",
                            size=11, color=ft.Colors.BLUE_300),
                    ft.Text(msg.text or "", size=11, color=ft.Colors.GREY_400,
                            max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                ],
                expand=True,
            ),
            ft.IconButton(ft.Icons.CLOSE, icon_size=14, on_click=cancelar_resposta),
        ])
        caixa_resposta_ativa.visible = True
        caixa_resposta_ativa.update()

    # Regista a função na sessão para que a classe ChatMessage a possa chamar
    page.session.store.set("func_iniciar_resposta", func_iniciar_resposta)

    # ── Receber mensagens ─────────────────────

    def on_message(mensagem: Message):
        nonlocal current_room, current_user, private_dest

        # ── Pin de mensagem ──
        if mensagem.message_type == "pin_message":
            if mensagem.room_id != current_room:
                return
            for ctrl in chat_list.controls:
                if isinstance(ctrl, ChatMessage) and ctrl.message.id == mensagem.id:
                    ctrl.aplicar_pin(mensagem.fixada)
                    break
            # Guardar na base de dados
            atualizar_fixada_mensagem(mensagem.id, 1 if mensagem.fixada else 0)
            print(f"Pin: mensagem de {mensagem.user_name} {'fixada' if mensagem.fixada else 'desafixada'}")
            atualizar_painel_fixadas()
            return

        # Filtrar visibilidade
        if mensagem.message_type in ("chat_message", "file_message"):
            if mensagem.room_id != current_room:
                return

        elif mensagem.message_type in ("private_message", "file_message_private"):
            eu_estou_envolvido = (mensagem.destinatario == current_user or mensagem.user_name == current_user)
            if not eu_estou_envolvido:
                return

        elif mensagem.message_type in ("edit_message", "delete_message", "reaction_message"):
            if mensagem.destinatario is None:
                if mensagem.room_id != current_room:
                    return
            else:
                eu_estou_envolvido = (mensagem.destinatario == current_user or mensagem.user_name == current_user)
                if not eu_estou_envolvido:
                    return

        # Nova mensagem
        if mensagem.message_type in ("chat_message", "private_message", "file_message", "file_message_private"):
            mensagem_visual = ChatMessage(mensagem)

            if mensagem.message_type in ("private_message", "file_message_private"):
                print(f"Privado: mensagem de {mensagem.user_name} para {mensagem.destinatario}")
                mensagem_visual.content_col.controls.append(
                    ft.Text("Privado", size=10, color=ft.Colors.GREY_500)
                )

            chat_list.controls.append(mensagem_visual)
            page.update()

            guardar_mensagem(
                mensagem.id,
                mensagem.user_name,
                mensagem.text,
                mensagem.message_type,
                mensagem.room_id,
                mensagem.destinatario,
                nome_ficheiro=mensagem.nome_ficheiro,
                dados_ficheiro=mensagem.dados_ficheiro,
                resposta_a_id=mensagem.resposta_a_id,
                resposta_a_autor=mensagem.resposta_a_autor,
                resposta_a_texto=mensagem.resposta_a_texto,
            )

        # Editar mensagem
        elif mensagem.message_type == "edit_message":
            for mensagem_visual in chat_list.controls:
                if isinstance(mensagem_visual, ChatMessage) and mensagem_visual.message.id == mensagem.id:
                    mensagem_visual.body_text.value = mensagem.text or ""
                    mensagem_visual.content_col.controls[2] = mensagem_visual.body_text
                    mensagem_visual.content_col.controls[3] = mensagem_visual.action_row
                    mensagem_visual.update()
                    break
            atualizar_texto_mensagem(mensagem.id, mensagem.text or "")

        # Apagar mensagem
        elif mensagem.message_type == "delete_message":
            for i in range(len(chat_list.controls)):
                mensagem_visual = chat_list.controls[i]
                if isinstance(mensagem_visual, ChatMessage) and mensagem_visual.message.id == mensagem.id:
                    del chat_list.controls[i]
                    page.update()
                    break
            apagar_mensagem_bd(mensagem.id)
            atualizar_painel_fixadas()

        # Reacao
        elif mensagem.message_type == "reaction_message":
            for mensagem_visual in chat_list.controls:
                if isinstance(mensagem_visual, ChatMessage) and mensagem_visual.message.id == mensagem.id:
                    mensagem_visual.apply_reaction(mensagem.emoji, mensagem.reactor)
                    atualizar_reactions_mensagem(mensagem.id, mensagem_visual.reactions)
                    break

    page.pubsub.subscribe(on_message)

    # ── Carregar mensagens guardadas ──────────

    def load_room_messages():
        if not current_room:
            return
        chat_list.controls.clear()

        for linha in ler_mensagens_sala(current_room):
            msg_id           = linha[0]
            autor            = linha[1]
            texto            = desencriptar(linha[2])
            tipo             = linha[3]
            sala             = linha[4]
            destinatario     = linha[5]
            reactions        = json.loads(linha[6]) if linha[6] else {}
            nome_ficheiro    = linha[7]
            dados_ficheiro   = linha[8]
            resposta_a_id    = linha[9]
            resposta_a_autor = linha[10]
            resposta_a_texto = linha[11]
            fixada           = bool(linha[12])

            msg_obj = Message(
                id=msg_id,
                user_name=autor,
                text=texto,
                message_type=tipo,
                room_id=sala,
                destinatario=destinatario,
                nome_ficheiro=nome_ficheiro,
                dados_ficheiro=dados_ficheiro,
                resposta_a_id=resposta_a_id,
                resposta_a_autor=resposta_a_autor,
                resposta_a_texto=resposta_a_texto,
                fixada=fixada,
            )

            mensagem_visual = ChatMessage(msg_obj, reactions=reactions)
            chat_list.controls.append(mensagem_visual)

        page.update()
        atualizar_painel_fixadas()

    # ── Interface ─────────────────────────────

    name_field = ft.TextField(label="O teu nome", autofocus=True)
    room_field  = ft.TextField(label="Nome da sala")

    login_dialog = ft.AlertDialog(
        open=True,
        modal=True,
        title=ft.Text("Bem-vindo!"),
        content=ft.Column([name_field, room_field], tight=True),
        actions=[ft.Button("Entrar", on_click=join_chat)],
    )
    page.overlay.append(login_dialog)

    chat_list = ft.ListView(expand=True, spacing=10, auto_scroll=True)

    # Painel de mensagens fixadas — aparece no topo do chat quando há mensagens fixadas
    painel_fixadas_lista = ft.Column([], spacing=2)
    painel_fixadas = ft.Container(
        content=ft.Column([
            ft.Row([
                ft.Icon(ft.Icons.PUSH_PIN, size=14, color=ft.Colors.AMBER_300),
                ft.Text("Mensagens fixadas", size=12, weight=ft.FontWeight.BOLD,
                        color=ft.Colors.AMBER_300),
            ], spacing=5),
            painel_fixadas_lista,
        ]),
        padding=ft.Padding(10, 6, 10, 6),
        bgcolor=ft.Colors.GREY_900,
        border_radius=5,
        border=ft.Border.all(1, ft.Colors.AMBER_700),
        visible=False,
        margin=ft.Margin(0, 0, 0, 5),
    )

    # Caixa de resposta ativa — aparece acima do campo de texto ao responder
    caixa_resposta_ativa = ft.Container(
        content=ft.Text(""),
        padding=ft.Padding(8, 4, 8, 4),
        border_radius=5,
        bgcolor=ft.Colors.GREY_800,
        border=ft.Border(left=ft.BorderSide(3, ft.Colors.BLUE_400)),
        visible=False,
    )

    message_field = ft.TextField(
        hint_text="Escreve uma mensagem...",
        min_lines=1,
        max_lines=5,
        shift_enter=True,
        filled=True,
        autofocus=True,
        expand=True,
        on_submit=send_message,
    )

    room_label = ft.Text("", weight=ft.FontWeight.BOLD)

    header = ft.Container(
        content=ft.Row([
            room_label,
            ft.Container(expand=True),
            ft.IconButton(ft.Icons.PERSON, tooltip="Utilizadores", on_click=toggle_sidebar),
            ft.IconButton(ft.Icons.LOGOUT, tooltip="Sair", on_click=lambda e: [
                chat_list.controls.clear(),
                setattr(login_dialog, "open", True),
                page.update(),
            ]),
        ]),
        padding=10,
        bgcolor=ft.Colors.GREY_800,
        border_radius=5,
        visible=False,
    )

    user_list = ft.Column([], spacing=8, expand=True)
    sidebar = ft.Container(
        content=user_list,
        width=150,
        padding=10,
        bgcolor=ft.Colors.GREY_900,
        border_radius=5,
        visible=False,
    )

    campo_caminho_ficheiro = ft.TextField(
        hint_text="Caminho do ficheiro (ex: C:/Users/Ruben/foto.png)",
        expand=True,
    )

    page.add(ft.Column([
        header,
        painel_fixadas,  # painel de mensagens fixadas
        ft.Row([
            ft.Container(
                content=chat_list,
                border=ft.Border.all(1, ft.Colors.OUTLINE),
                border_radius=5,
                padding=10,
                expand=True,
            ),
            sidebar,
        ], expand=True),
        caixa_resposta_ativa,  # caixa de citação ao responder
        # Linha para enviar ficheiro
        ft.Row([
            campo_caminho_ficheiro,
            ft.IconButton(ft.Icons.ATTACH_FILE, tooltip="Enviar ficheiro", on_click=enviar_ficheiro),
        ]),
        # Linha para escrever e enviar mensagem
        ft.Row([
            message_field,
            ft.IconButton(ft.Icons.SEND_ROUNDED, on_click=send_message),
        ]),
    ], expand=True))


ft.run(main, host="0.0.0.0", port=8550)