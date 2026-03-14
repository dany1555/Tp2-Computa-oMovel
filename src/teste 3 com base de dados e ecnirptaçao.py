from dataclasses import dataclass
import sqlite3
import json
import uuid
import flet as ft
from cryptography.fernet import Fernet  # Fernet é a biblioteca que encripta e desencripta texto

REACTION_EMOJIS = ["👍", "❤️", "😂", "😮", "😢", "👏"]


# ─────────────────────────────────────────────
#  ENCRIPTAÇÃO
#  A chave é guardada no ficheiro "chave.key"
#  Se não existir, cria uma nova automaticamente
# ─────────────────────────────────────────────

def carregar_chave():
    import os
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
#  BASE DE DADOS (SQLite)
#  Um único ficheiro "chat.db" guarda tudo
# ─────────────────────────────────────────────

def ligar_bd():
    return sqlite3.connect("chat.db")

def criar_tabelas():
    ligacao = ligar_bd()
    ligacao.execute("""
        CREATE TABLE IF NOT EXISTS mensagens (
            id            TEXT PRIMARY KEY,
            autor         TEXT NOT NULL,
            texto         TEXT,
            tipo          TEXT NOT NULL,
            sala          TEXT,
            destinatario  TEXT,
            reactions     TEXT DEFAULT '{}'
        )
    """)
    ligacao.commit()
    ligacao.close()

criar_tabelas()


# ─────────────────────────────────────────────
#  FUNÇÕES DE BASE DE DADOS
# ─────────────────────────────────────────────

def guardar_mensagem(id, autor, texto, tipo, sala, destinatario):
    ligacao = ligar_bd()
    ligacao.execute(
        "INSERT INTO mensagens (id, autor, texto, tipo, sala, destinatario, reactions) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (id, autor, encriptar(texto), tipo, sala, destinatario, "{}")
    )
    ligacao.commit()
    ligacao.close()

def ler_mensagens_sala(sala):
    ligacao = ligar_bd()
    linhas = ligacao.execute(
        "SELECT id, autor, texto, tipo, sala, destinatario, reactions FROM mensagens WHERE sala = ? AND (destinatario IS NULL OR destinatario = '')",
        (sala,)
    ).fetchall()  # fetchall() busca todos os resultados da base de dados
    ligacao.close()
    return linhas

def ler_mensagens_privadas(utilizador1, utilizador2):
    ligacao = ligar_bd()
    linhas = ligacao.execute(
        """SELECT id, autor, texto, tipo, sala, destinatario, reactions FROM mensagens
           WHERE (autor = ? AND destinatario = ?) OR (autor = ? AND destinatario = ?)""",
        (utilizador1, utilizador2, utilizador2, utilizador1)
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

def apagar_mensagem_bd(msg_id):
    ligacao = ligar_bd()
    ligacao.execute("DELETE FROM mensagens WHERE id = ?", (msg_id,))
    ligacao.commit()
    ligacao.close()


# ─────────────────────────────────────────────
#  MODELO DE DADOS
# ─────────────────────────────────────────────

@dataclass
class Message:
    id: str | None
    user_name: str
    text: str | None
    message_type: str
    room_id: str | None
    destinatario: str | None = None
    emoji: str | None = None
    reactor: str | None = None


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
        self.action_row   = ft.Row([self.btn_react, self.btn_edit, self.btn_del], spacing=2)

        self.content_col = ft.Column(
            tight=True,
            spacing=4,
            controls=[
                self.name_text,     # índice 0
                self.body_text,     # índice 1
                self.action_row,    # índice 2
                self.emoji_picker,  # índice 3
                self.chips_row,     # índice 4
            ],
        )

        self.controls = [self.avatar, self.content_col]

    def did_mount(self):
        current_user = self.page.session.store.get("user_name")
        sou_o_autor = current_user == self.message.user_name
        self.btn_edit.visible = sou_o_autor
        self.btn_del.visible  = sou_o_autor
        self.rebuild_chips()
        self.update()

    def pick_color(self, name):
        colors = [ft.Colors.BLUE, ft.Colors.RED, ft.Colors.GREEN, ft.Colors.ORANGE,
                  ft.Colors.PURPLE, ft.Colors.TEAL, ft.Colors.PINK, ft.Colors.INDIGO]
        return colors[hash(name) % len(colors)]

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
        print(f"😄 {current_user} reagiu com {emoji} a uma mensagem de {self.message.user_name}")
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
        self.content_col.controls[1] = edit_field
        self.content_col.controls[2] = ft.Row([
            ft.IconButton(ft.Icons.CHECK, icon_size=14, on_click=lambda e: self.finish_edit(edit_field)),
            ft.IconButton(ft.Icons.CLOSE, icon_size=14, on_click=self.cancel_edit),
        ])
        self.update()

    def cancel_edit(self, e):
        self.content_col.controls[1] = self.body_text
        self.content_col.controls[2] = self.action_row
        self.update()

    def finish_edit(self, edit_field):
        new_text = edit_field.value.strip()
        if not new_text:
            return self.cancel_edit(None)
        print(f"✏️  {self.message.user_name} editou uma mensagem")
        self.body_text.value = new_text
        self.content_col.controls[1] = self.body_text
        self.content_col.controls[2] = self.action_row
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
        print(f"🗑️  {self.message.user_name} apagou uma mensagem")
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

    # ── Sidebar de utilizadores ───────────────

    def refresh_user_list():
        user_list.controls.clear()
        if not current_room:
            return

        users = set()
        for linha in ler_mensagens_sala(current_room):
            users.add(linha[1])  # índice 1 = autor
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

    # ── Entrar na sala ────────────────────────

    def join_chat(e):
        nonlocal current_room, current_user

        if not name_field.value:
            name_field.error_text = "Obrigatório"
            name_field.update()
            return
        if not room_field.value:
            room_field.error_text = "Obrigatório"
            room_field.update()
            return

        current_user = name_field.value
        current_room = room_field.value

        page.session.store.set("user_name", current_user)
        page.session.store.set("room_id", current_room)

        print(f"✅ {current_user} entrou na sala '{current_room}'")
        login_dialog.open = False
        message_field.prefix = ft.Text(f"{current_user}: ")
        room_label.value = f"Sala: {current_room}"
        header.visible = True

        load_room_messages()
        page.update()

    # ── Enviar mensagem ───────────────────────

    async def send_message(e):
        if not message_field.value or not current_room or not current_user:
            return

        if private_dest:
            tipo_de_mensagem = "private_message"
        else:
            tipo_de_mensagem = "chat_message"

        print(f"📤 {current_user} enviou mensagem")
        page.pubsub.send_all(Message(
            id=str(uuid.uuid4()),
            user_name=current_user,
            text=message_field.value,
            message_type=tipo_de_mensagem,
            room_id=current_room,
            destinatario=private_dest,
        ))

        message_field.value = ""
        await message_field.focus()

    # ── Receber mensagens ─────────────────────

    def on_message(mensagem: Message):
        nonlocal current_room, current_user, private_dest

        # Filtrar o que este cliente deve ver
        if mensagem.message_type == "chat_message":
            if mensagem.room_id != current_room:
                return

        elif mensagem.message_type == "private_message":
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
        if mensagem.message_type in ("chat_message", "private_message"):
            mensagem_visual = ChatMessage(mensagem)
            if mensagem.message_type == "private_message":
                print(f"🔒 Mensagem privada de {mensagem.user_name} para {mensagem.destinatario}")
                mensagem_visual.content_col.controls.append(
                    ft.Text("🔒 Privado", size=10, color=ft.Colors.GREY_500)
                )
            chat_list.controls.append(mensagem_visual)
            page.update()
            # Guardar na base de dados (texto fica encriptado automaticamente)
            guardar_mensagem(
                mensagem.id,
                mensagem.user_name,
                mensagem.text,
                mensagem.message_type,
                mensagem.room_id,
                mensagem.destinatario,
            )

        # Editar mensagem
        elif mensagem.message_type == "edit_message":
            for mensagem_visual in chat_list.controls:
                if isinstance(mensagem_visual, ChatMessage) and mensagem_visual.message.id == mensagem.id:
                    mensagem_visual.body_text.value = mensagem.text or ""
                    mensagem_visual.content_col.controls[1] = mensagem_visual.body_text
                    mensagem_visual.content_col.controls[2] = mensagem_visual.action_row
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

        # Reação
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
            # linha = (id, autor, texto_encriptado, tipo, sala, destinatario, reactions)
            msg_id       = linha[0]
            autor        = linha[1]
            texto        = desencriptar(linha[2])  # desencriptar ao carregar
            tipo         = linha[3]
            sala         = linha[4]
            destinatario = linha[5]
            reactions    = json.loads(linha[6]) if linha[6] else {}

            msg_obj = Message(
                id=msg_id,
                user_name=autor,
                text=texto,
                message_type=tipo,
                room_id=sala,
                destinatario=destinatario,
            )

            mensagem_visual = ChatMessage(msg_obj, reactions=reactions)
            chat_list.controls.append(mensagem_visual)

        page.update()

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

    page.add(ft.Column([
        header,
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
        ft.Row([message_field, ft.IconButton(ft.Icons.SEND_ROUNDED, on_click=send_message)]),
    ], expand=True))


ft.run(main, host="0.0.0.0", port=8550)