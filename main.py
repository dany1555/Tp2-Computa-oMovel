from dataclasses import dataclass
import os
import json
import uuid
import flet as ft


# -----------------------------
#   DATA MODEL
# -----------------------------
@dataclass
class Message:
    # Representa uma mensagem no sistema.
    # id: identificador único (necessário para editar/apagar)
    # user_name: autor da mensagem
    # text: conteúdo textual da mensagem
    # message_type: tipo ('chat_message' = pública; 'private_message' = privada; 'edit_message' = edição; 'delete_message' = remoção)
    # room_id: sala à qual a mensagem pertence
    # destinatario: quando é privada, indica o utilizador que deve receber
    id: str | None
    user_name: str
    text: str | None
    message_type: str  # chat_message | private_message | login_message | edit_message | delete_message
    room_id: str | None
    destinatario: str | None = None


# -----------------------------
#   FILE STORAGE HELPERS
# -----------------------------

def _room_filename(room_id: str) -> str:
    return f"room_{room_id}.json"


def _private_filename(u1: str, u2: str) -> str:
    users = sorted([u1, u2])
    return f"private_{users[0]}_{users[1]}.json"


def load_messages(room_id: str):
    fn = _room_filename(room_id)
    if os.path.exists(fn):
        with open(fn, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_message(room_id: str, msg_data: dict):
    # Guarda mensagem pública (da sala). Gera 'id' se faltar.
    fn = _room_filename(room_id)
    msgs = load_messages(room_id)
    if "id" not in msg_data or not msg_data["id"]:
        msg_data["id"] = str(uuid.uuid4())
    msgs.append(msg_data)
    with open(fn, "w", encoding="utf-8") as f:
        json.dump(msgs, f, ensure_ascii=False, indent=2)


def update_message_text(room_id: str, msg_id: str, new_text: str):
    # Atualiza o texto de uma mensagem pública pela 'id'.
    fn = _room_filename(room_id)
    msgs = load_messages(room_id)
    for m in msgs:
        if m.get("id") == msg_id:
            m["text"] = new_text
            break
    with open(fn, "w", encoding="utf-8") as f:
        json.dump(msgs, f, ensure_ascii=False, indent=2)


def delete_message_from_file(room_id: str, msg_id: str):
    # Remove uma mensagem pública do ficheiro pela 'id'.
    fn = _room_filename(room_id)
    msgs = load_messages(room_id)
    msgs = [m for m in msgs if m.get("id") != msg_id]
    with open(fn, "w", encoding="utf-8") as f:
        json.dump(msgs, f, ensure_ascii=False, indent=2)


def load_private_messages(u1: str, u2: str):
    fn = _private_filename(u1, u2)
    if os.path.exists(fn):
        with open(fn, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_private_message(u1: str, u2: str, msg_data: dict):
    # Guarda mensagem privada entre u1 e u2. Gera 'id' se faltar.
    fn = _private_filename(u1, u2)
    msgs = load_private_messages(u1, u2)
    if "id" not in msg_data or not msg_data["id"]:
        msg_data["id"] = str(uuid.uuid4())
    msgs.append(msg_data)
    with open(fn, "w", encoding="utf-8") as f:
        json.dump(msgs, f, ensure_ascii=False, indent=2)



def update_private_message_text(u1: str, u2: str, msg_id: str, new_text: str):
    # Atualiza o texto de uma mensagem privada pela 'id'.
    fn = _private_filename(u1, u2)
    msgs = load_private_messages(u1, u2)
    for m in msgs:
        if m.get("id") == msg_id:
            m["text"] = new_text
            break
    with open(fn, "w", encoding="utf-8") as f:
        json.dump(msgs, f, ensure_ascii=False, indent=2)


def delete_private_message_from_file(u1: str, u2: str, msg_id: str):
    # Remove uma mensagem privada do ficheiro pela 'id'.
    fn = _private_filename(u1, u2)
    msgs = load_private_messages(u1, u2)
    msgs = [m for m in msgs if m.get("id") != msg_id]
    with open(fn, "w", encoding="utf-8") as f:
        json.dump(msgs, f, ensure_ascii=False, indent=2)


# -----------------------------
#   CHAT MESSAGE UI CONTROL
# -----------------------------
@ft.control
class ChatMessage(ft.Row):
    def __init__(self, message: Message):
        super().__init__()
        self.message = message
        self.vertical_alignment = ft.CrossAxisAlignment.START

        self.avatar = ft.CircleAvatar(
            content=ft.Text(self.get_initials(self.message.user_name)),
            color=ft.Colors.WHITE,
            bgcolor=self.get_avatar_color(self.message.user_name),
        )

        # main content column
        self.author_text = ft.Text(self.message.user_name, weight=ft.FontWeight.BOLD)
        self.text_widget = ft.Text(self.message.text or "", selectable=True)

        # action buttons (visible only for author)
        self.btn_edit = ft.IconButton(
            icon=ft.Icons.EDIT,
            icon_size=16,
            tooltip="Editar mensagem",
            on_click=self._start_edit,
            visible=False,  # toggled in did_mount when page/session is available
        )
        self.btn_delete = ft.IconButton(
            icon=ft.Icons.DELETE,
            icon_size=16,
            tooltip="Eliminar mensagem",
            on_click=self._delete_msg,
            visible=False,
        )
        self.actions_row = ft.Row([self.btn_edit, self.btn_delete], spacing=5)

        self.content_column = ft.Column(
            tight=True,
            spacing=5,
            controls=[self.author_text, self.text_widget, self.actions_row],
        )

        # assemble row
        self.controls = [self.avatar, self.content_column]

    # ------ lifecycle to toggle buttons visibility for the author only
    def did_mount(self):
        try:
            current_user = self.page.session.store.get("user_name")
        except Exception:
            current_user = None
        is_author = current_user and (current_user == self.message.user_name)
        self.btn_edit.visible = is_author
        self.btn_delete.visible = is_author
        self.update()

    # ------ helpers
    def get_initials(self, user_name: str):
        return user_name[:1].upper() if user_name else "?"

    def get_avatar_color(self, user_name: str):
        colors_lookup = [
            ft.Colors.AMBER, ft.Colors.BLUE, ft.Colors.BROWN, ft.Colors.CYAN,
            ft.Colors.GREEN, ft.Colors.INDIGO, ft.Colors.LIME, ft.Colors.ORANGE,
            ft.Colors.PINK, ft.Colors.PURPLE, ft.Colors.RED, ft.Colors.TEAL,
            ft.Colors.YELLOW,
        ]
        return colors_lookup[hash(user_name) % len(colors_lookup)]

    # ------ edit/delete handlers
    def _start_edit(self, e):
        """Inicia a edição: substitui o texto por um campo de edição e mostra ações Guardar/Cancelar."""
        # replace text with a TextField + save/cancel
        tf = ft.TextField(value=self.text_widget.value, autofocus=True, expand=False)
        btn_ok = ft.IconButton(icon=ft.Icons.CHECK, icon_size=16,
                               tooltip="Guardar", on_click=lambda ev: self._finish_edit(ev, tf))
        btn_cancel = ft.IconButton(icon=ft.Icons.CLOSE, icon_size=16,
                                   tooltip="Cancelar", on_click=lambda ev: self._cancel_edit(ev))
        self.content_column.controls[1] = tf
        self.content_column.controls[2] = ft.Row([btn_ok, btn_cancel], spacing=5)
        self.update()

    def _cancel_edit(self, e):
        # restore original widgets
        self.content_column.controls[1] = self.text_widget
        self.content_column.controls[2] = self.actions_row
        self.update()

    def _finish_edit(self, e, tf: ft.TextField):
        """Conclui a edição: aplica o novo texto, repõe o layout e emite evento de edição."""
        new_text = tf.value.strip()
        if new_text == "":
            # empty edit acts like cancel
            self._cancel_edit(e)
            return
        # update UI immediately
        self.text_widget.value = new_text
        self.content_column.controls[1] = self.text_widget
        self.content_column.controls[2] = self.actions_row
        self.update()
        # broadcast edit event so all clients update & persist
        self.page.pubsub.send_all(
            Message(
                id=self.message.id,
                user_name=self.message.user_name,
                text=new_text,
                message_type="edit_message",
                room_id=self.message.room_id,
                destinatario=self.message.destinatario,
            )
        )

    def _delete_msg(self, e):
        """Elimina a mensagem: oculta na UI e emite evento de remoção para sincronizar/persistir."""
        # hide immediately
        self.visible = False
        self.update()
        # broadcast delete event
        self.page.pubsub.send_all(
            Message(
                id=self.message.id,
                user_name=self.message.user_name,
                text=None,
                message_type="delete_message",
                room_id=self.message.room_id,
                destinatario=self.message.destinatario,
            )
        )
# -----------------------------
#   MAIN APP
# -----------------------------

def main(page: ft.Page):
    page.title = "Flet Chat"
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
    page.vertical_alignment = ft.MainAxisAlignment.START

    # ---- STATE
    current_room_id: str | None = None
    current_user_name: str | None = None
    current_destinatario: str | None = None
    users_in_room = set()
    sidebar_visible = False

    # ---- helpers
    def refresh_sidebar_users():
        user_list.controls.clear()
        if not current_room_id:
            return
        messages = load_messages(current_room_id)
        users_in_room.clear()
        for m in messages:
            users_in_room.add(m.get("user_name"))
        if current_user_name:
            users_in_room.add(current_user_name)
        for user in sorted(u for u in users_in_room if u):
            bg = ft.Colors.BLUE_500 if current_destinatario == user else ft.Colors.GREY_900
            user_list.controls.append(
                ft.Container(
                    content=ft.Row(
                        [
                            ft.CircleAvatar(
                                content=ft.Text(user[:1].capitalize()),
                                color=ft.Colors.WHITE,
                                bgcolor=ft.Colors.BLUE,
                                radius=20,
                            ),
                            ft.Text(
                                user,
                                size=12,
                                color=ft.Colors.WHITE if current_destinatario == user else ft.Colors.WHITE70,
                            ),
                        ],
                        spacing=5,
                        alignment=ft.MainAxisAlignment.START,
                    ),
                    padding=5,
                    border_radius=5,
                    bgcolor=bg,
                    on_click=lambda e, u=user: select_user(u),
                )
            )
        page.update()

    # ---- private selection
    def select_user(user: str):
        nonlocal current_destinatario
        if current_destinatario == user:
            # toggle off
            current_destinatario = None
            new_message.hint_text = "Write a message..."
            print(f"🔓 Privado com {user} terminado.")
        else:
            current_destinatario = user
            new_message.hint_text = f"Mensagem privada para {user}..."
            print(f"🔒 Entrou em privado com {user}")
        refresh_sidebar_users()
        page.update()

    def toggle_sidebar(e=None):
        nonlocal sidebar_visible
        sidebar_visible = not sidebar_visible
        user_sidebar.visible = sidebar_visible
        if sidebar_visible:
            refresh_sidebar_users()
        page.update()

    # ---- join
    def join_chat_click(e):
        nonlocal current_room_id, current_user_name
        if not join_user_name.value:
            join_user_name.error_text = "Name cannot be blank!"
            join_user_name.update()
            return
        if not join_room_name.value:
            join_room_name.error_text = "Room name cannot be blank!"
            join_room_name.update()
            return
        current_user_name = join_user_name.value
        current_room_id = join_room_name.value

        # persist for controls
        page.session.store.set("user_name", current_user_name)
        page.session.store.set("room_id", current_room_id)

        welcome_dlg.open = False
        new_message.prefix = ft.Text(f"{current_user_name}: ")
        header_room_text.value = f"Sala: {current_room_id}"
        header.visible = True
        back_to_login_btn.visible = True
        private_msg_btn.visible = True

        load_room_messages()
        page.update()

    # ---- send message
    async def send_message_click(e):
        if not new_message.value or not current_room_id or not current_user_name:
            return
        msg_id = str(uuid.uuid4())
        if current_destinatario:
            # private
            page.pubsub.send_all(
                Message(
                    id=msg_id,
                    user_name=current_user_name,
                    text=new_message.value,
                    message_type="private_message",
                    room_id=current_room_id,
                    destinatario=current_destinatario,
                )
            )
        else:
            # public chat
            page.pubsub.send_all(
                Message(
                    id=msg_id,
                    user_name=current_user_name,
                    text=new_message.value,
                    message_type="chat_message",
                    room_id=current_room_id,
                    destinatario=None,
                )
            )
        new_message.value = ""
        await new_message.focus()

    # ---- back
    def go_back_to_login(e):
        chat.controls.clear()
        welcome_dlg.open = True
        page.update()

    # ---- on message receive (broadcast)
    def on_message(message: Message):
        # FILTRAGEM DE VISIBILIDADE
        # - chat_message: só na sala atual
        # - private_message: só autor e destinatario vêem
        # - edit/delete: aplicam-se ao mesmo escopo (sala ou conversa privada)
        if message.message_type == "chat_message":
            if message.room_id != current_room_id:
                return
        elif message.message_type == "private_message":
            # show only if I am sender or destinatario
            if not (message.destinatario == current_user_name or message.user_name == current_user_name):
                return
        elif message.message_type in ("edit_message", "delete_message"):
            # Route edits/deletes appropriately by scope
            if message.destinatario is None:
                # room scope: ensure same room
                if message.room_id != current_room_id:
                    return
            else:
                # private scope: ensure I'm part of the conversation
                if not (message.destinatario == current_user_name or message.user_name == current_user_name):
                    return
        # RENDER / APPLY
        if message.message_type in ("chat_message", "private_message"):
            w = ChatMessage(message)
            if message.message_type == "private_message":
                # add a small lock tag
                w.content_column.controls.append(
                    ft.Text("🔒 Mensagem Privada", size=10, color=ft.Colors.GREY_600)
                )
            chat.controls.append(w)
            page.update()
            # persist
            if message.message_type == "chat_message":
                save_message(message.room_id, message.__dict__)
            elif message.message_type == "private_message":
                save_private_message(message.user_name, message.destinatario, message.__dict__)


        elif message.message_type == "edit_message":
            # find widget and update
            for ctrl in chat.controls:
                if isinstance(ctrl, ChatMessage) and ctrl.message.id == message.id:
                    ctrl.text_widget.value = message.text or ""
                    ctrl.content_column.controls[1] = ctrl.text_widget
                    ctrl.content_column.controls[2] = ctrl.actions_row
                    ctrl.update()
                    break
            # persist change
            if message.destinatario is None:
                update_message_text(message.room_id, message.id, message.text or "")
            else:
                update_private_message_text(message.user_name, message.destinatario, message.id, message.text or "")

        elif message.message_type == "delete_message":
            # hide/remove widget
            idx_to_remove = None
            for i, ctrl in enumerate(chat.controls):
                if isinstance(ctrl, ChatMessage) and ctrl.message.id == message.id:
                    idx_to_remove = i
                    break
            if idx_to_remove is not None:
                del chat.controls[idx_to_remove]
                page.update()
            # persist delete
            if message.destinatario is None:
                delete_message_from_file(message.room_id, message.id)
            else:
                delete_private_message_from_file(message.user_name, message.destinatario, message.id)

    page.pubsub.subscribe(on_message)

    # ---- login dialog
    join_user_name = ft.TextField(label="Enter your name", autofocus=True)
    join_room_name = ft.TextField(label="Room name", hint_text="Sala Geral")

    welcome_dlg = ft.AlertDialog(
        open=True,
        modal=True,
        title=ft.Text("Welcome!"),
        content=ft.Column([join_user_name, join_room_name], tight=True),
        actions=[ft.Button("Join chat", on_click=join_chat_click)],
    )
    page.overlay.append(welcome_dlg)

    # ---- chat area
    chat = ft.ListView(expand=True, spacing=10, auto_scroll=False)

    new_message = ft.TextField(
        hint_text="Write a message...",
        min_lines=1,
        max_lines=5,
        shift_enter=True,
        filled=True,
        autofocus=True,
        on_submit=send_message_click,
    )
    send_button = ft.IconButton(icon=ft.Icons.SEND_ROUNDED, tooltip="Send", on_click=send_message_click)

    # ---- header
    back_to_login_btn = ft.IconButton(icon=ft.Icons.LOGOUT, visible=False, on_click=go_back_to_login)
    private_msg_btn = ft.IconButton(icon=ft.Icons.PERSON, tooltip="Users", visible=False, on_click=toggle_sidebar)
    header_room_text = ft.Text("Sala: Geral", weight=ft.FontWeight.BOLD)

    header = ft.Container(
        content=ft.Row(
            [header_room_text, ft.Container(expand=True), private_msg_btn, back_to_login_btn],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        ),
        padding=10,
        bgcolor=ft.Colors.GREY_800,
        border_radius=5,
        visible=False,
    )

    # ---- sidebar
    user_list = ft.Column([], spacing=10, expand=True)
    user_sidebar = ft.Container(
        content=user_list,
        width=150,
        padding=10,
        bgcolor=ft.Colors.GREY_900,
        border_radius=5,
        visible=False,
    )

    # ---- page layout
    page.add(
        ft.Column(
            [
                header,
                ft.Row(
                    [
                        ft.Container(
                            content=chat,
                            border=ft.Border.all(1, ft.Colors.OUTLINE),
                            border_radius=5,
                            padding=10,
                            expand=True,
                        ),
                        user_sidebar,
                    ],
                    expand=True,
                ),
                ft.Row([new_message, send_button]),
            ],
            expand=True,
        )
    )

    # ---- load
    def load_room_messages():
        if not current_room_id:
            return
        chat.controls.clear()
        msgs = load_messages(current_room_id)
        for m in msgs:
            try:
                msg_obj = Message(**m)
            except TypeError:
                # back-compat if file had no id
                msg_obj = Message(
                    id=m.get("id") or str(uuid.uuid4()),
                    user_name=m.get("user_name",""),
                    text=m.get("text",""),
                    message_type=m.get("message_type","chat_message"),
                    room_id=m.get("room_id", current_room_id),
                    destinatario=m.get("destinatario"),
                )
            widget = ChatMessage(msg_obj)
            if msg_obj.message_type == "private_message":
                widget.content_column.controls.append(
                    ft.Text("🔒 Mensagem Privada", size=10, color=ft.Colors.GREY_600)
                )
            chat.controls.append(widget)
        page.update()

    welcome_dlg.on_close = lambda e: load_room_messages()


ft.run(main, host="0.0.0.0", port=8550)
