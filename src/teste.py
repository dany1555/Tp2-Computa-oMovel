from dataclasses import dataclass
import os
import json
import uuid
import flet as ft

REACTION_EMOJIS = ["👍", "❤️", "😂", "😮", "😢", "👏"]


# ─────────────────────────────────────────────
#  MODELO DE DADOS
# ─────────────────────────────────────────────

@dataclass
class Message:
    id: str | None
    user_name: str
    text: str | None
    message_type: str   # chat_message | private_message | edit_message | delete_message | reaction_message
    room_id: str | None
    destinatario: str | None = None
    emoji: str | None = None
    reactor: str | None = None


# ─────────────────────────────────────────────
#  GUARDAR / CARREGAR MENSAGENS
# ─────────────────────────────────────────────

def load_messages(room_id):
    path = f"room_{room_id}.json"
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def save_messages(room_id, messages):
    path = f"room_{room_id}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(messages, f, ensure_ascii=False, indent=2)

def add_message(room_id, msg_dict):
    messages = load_messages(room_id)
    messages.append(msg_dict)
    save_messages(room_id, messages)

def update_message_text(room_id, msg_id, new_text):
    messages = load_messages(room_id)
    for m in messages:
        if m.get("id") == msg_id:
            m["text"] = new_text
    save_messages(room_id, messages)

def update_message_reactions(room_id, msg_id, reactions):
    messages = load_messages(room_id)
    for m in messages:
        if m.get("id") == msg_id:
            m["reactions"] = reactions
    save_messages(room_id, messages)

def delete_message(room_id, msg_id):
    messages = load_messages(room_id)
    new_list = []
    for m in messages:
        if m.get("id") != msg_id:
            new_list.append(m)
    save_messages(room_id, new_list)

def load_private_messages(utilizador1, utilizador2):
    users = sorted([utilizador1, utilizador2])
    path = f"private_{users[0]}_{users[1]}.json"
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def save_private_messages(utilizador1, utilizador2, messages):
    users = sorted([utilizador1, utilizador2])
    path = f"private_{users[0]}_{users[1]}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(messages, f, ensure_ascii=False, indent=2)

def add_private_message(utilizador1, utilizador2, msg_dict):
    messages = load_private_messages(utilizador1, utilizador2)
    messages.append(msg_dict)
    save_private_messages(utilizador1, utilizador2, messages)

def update_private_text(utilizador1, utilizador2, msg_id, new_text):
    messages = load_private_messages(utilizador1, utilizador2)
    for m in messages:
        if m.get("id") == msg_id:
            m["text"] = new_text
    save_private_messages(utilizador1, utilizador2, messages)

def update_private_reactions(utilizador1, utilizador2, msg_id, reactions):
    messages = load_private_messages(utilizador1, utilizador2)
    for m in messages:
        if m.get("id") == msg_id:
            m["reactions"] = reactions
    save_private_messages(utilizador1, utilizador2, messages)

def delete_private_message(utilizador1, utilizador2, msg_id):
    messages = load_private_messages(utilizador1, utilizador2)
    new_list = []
    for m in messages:
        if m.get("id") != msg_id:
            new_list.append(m)
    save_private_messages(utilizador1, utilizador2, new_list)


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

        # Avatar com inicial do nome
        self.avatar = ft.CircleAvatar(
            content=ft.Text(message.user_name[:1].upper()),
            color=ft.Colors.WHITE,
            bgcolor=self.pick_color(message.user_name),
        )

        # Nome e texto da mensagem
        self.name_text = ft.Text(message.user_name, weight=ft.FontWeight.BOLD)
        self.body_text = ft.Text(message.text or "", selectable=True)

        # Botões de ação
        self.btn_react = ft.IconButton(ft.Icons.ADD_REACTION_OUTLINED, icon_size=14,
                                       tooltip="Reagir", on_click=self.toggle_picker)
        self.btn_edit  = ft.IconButton(ft.Icons.EDIT, icon_size=14,
                                       tooltip="Editar", on_click=self.start_edit, visible=False)
        self.btn_del   = ft.IconButton(ft.Icons.DELETE, icon_size=14,
                                       tooltip="Apagar", on_click=self.do_delete, visible=False)

        # Picker de emojis (escondido até clicar no botão reagir)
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

        # Chips das reações ativas (preenchidos em did_mount)
        self.chips_row = ft.Row([], spacing=4, wrap=True)

        # Linha com os botões de ação
        self.action_row = ft.Row([self.btn_react, self.btn_edit, self.btn_del], spacing=2)

        # Coluna principal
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
        # Só aqui temos acesso ao page e ao utilizador atual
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
            # reactions[emoji] é simplesmente uma lista de quem reagiu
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

        # se ninguém reagiu, remove o emoji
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

        # Recolher todos os utilizadores que escreveram na sala
        users = set()
        for m in load_messages(current_room):
            users.add(m.get("user_name"))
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

        # Nova mensagem atualizdada
        if mensagem.message_type in ("chat_message", "private_message"):
            mensagem_visual = ChatMessage(mensagem)
            if mensagem.message_type == "private_message":
                mensagem_visual.content_col.controls.append(
                    ft.Text("🔒 Privado", size=10, color=ft.Colors.GREY_500)
                )
            chat_list.controls.append(mensagem_visual)
            page.update()
            if mensagem.message_type == "chat_message":
                dados_a_guardar = {
                    "id": mensagem.id,
                    "user_name": mensagem.user_name,
                    "text": mensagem.text,
                    "message_type": mensagem.message_type,
                    "room_id": mensagem.room_id,
                    "destinatario": mensagem.destinatario,
                    "reactions": {},
                }
                add_message(mensagem.room_id, dados_a_guardar)
            else:
                dados_a_guardar = {
                    "id": mensagem.id,
                    "user_name": mensagem.user_name,
                    "text": mensagem.text,
                    "message_type": mensagem.message_type,
                    "room_id": mensagem.room_id,
                    "destinatario": mensagem.destinatario,
                    "reactions": {},
                }
                add_private_message(mensagem.user_name, mensagem.destinatario, dados_a_guardar)

        # Editar mensagem
        elif mensagem.message_type == "edit_message":
            for mensagem_visual in chat_list.controls:
                if isinstance(mensagem_visual, ChatMessage) and mensagem_visual.message.id == mensagem.id:
                    mensagem_visual.body_text.value = mensagem.text or ""
                    mensagem_visual.content_col.controls[1] = mensagem_visual.body_text
                    mensagem_visual.content_col.controls[2] = mensagem_visual.action_row
                    mensagem_visual.update()
                    break
            if mensagem.destinatario is None:
                update_message_text(mensagem.room_id, mensagem.id, mensagem.text or "")
            else:
                update_private_text(mensagem.user_name, mensagem.destinatario, mensagem.id, mensagem.text or "")

        # Apagar mensagem
        elif mensagem.message_type == "delete_message":
            for i in range(len(chat_list.controls)):
                mensagem_visual = chat_list.controls[i]
                if isinstance(mensagem_visual, ChatMessage) and mensagem_visual.message.id == mensagem.id:
                    del chat_list.controls[i]
                    page.update()
                    break
            if mensagem.destinatario is None:
                delete_message(mensagem.room_id, mensagem.id)
            else:
                delete_private_message(mensagem.user_name, mensagem.destinatario, mensagem.id)

        # Reação
        elif mensagem.message_type == "reaction_message":
            for mensagem_visual in chat_list.controls:
                if isinstance(mensagem_visual, ChatMessage) and mensagem_visual.message.id == mensagem.id:
                    mensagem_visual.apply_reaction(mensagem.emoji, mensagem.reactor)
                    if mensagem.destinatario is None:
                        update_message_reactions(mensagem.room_id, mensagem.id, mensagem_visual.reactions)
                    else:
                        update_private_reactions(mensagem.user_name, mensagem.destinatario, mensagem.id, mensagem_visual.reactions)
                    break

    page.pubsub.subscribe(on_message)

    # ── Carregar mensagens guardadas ──────────

    def load_room_messages():
        if not current_room:
            return
        chat_list.controls.clear()

        for m in load_messages(current_room):
            # Tirar as reações do dicionário antes de criar a Message
            reactions = m.pop("reactions", {})

            # Criar o objeto Message campo a campo (sem truques)
            msg_obj = Message(
                id=m.get("id"),
                user_name=m.get("user_name", ""),
                text=m.get("text", ""),
                message_type=m.get("message_type", "chat_message"),
                room_id=m.get("room_id", current_room),
                destinatario=m.get("destinatario"),
                emoji=m.get("emoji"),
                reactor=m.get("reactor"),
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