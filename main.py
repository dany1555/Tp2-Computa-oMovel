from dataclasses import dataclass
import os
import json
import flet as ft


# -----------------------------
#   MESSAGE MODEL
# -----------------------------
@dataclass
class Message:
    user_name: str
    text: str
    message_type: str
    room_id: str
    recipient: str = None


# -----------------------------
#   CHAT MESSAGE UI
# -----------------------------
@ft.control
class ChatMessage(ft.Row):
    def __init__(self, message: Message):
        super().__init__()
        self.message = message
        self.vertical_alignment = ft.CrossAxisAlignment.START

        self.controls = [
            ft.CircleAvatar(
                content=ft.Text(self.get_initials(self.message.user_name)),
                color=ft.Colors.WHITE,
                bgcolor=self.get_avatar_color(self.message.user_name),
            ),
            ft.Column(
                tight=True,
                spacing=5,
                controls=[
                    ft.Text(self.message.user_name, weight=ft.FontWeight.BOLD),
                    ft.Text(self.message.text, selectable=True),
                ],
            ),
        ]

    def get_initials(self, user_name: str):
        return user_name[:1].upper() if user_name else "?"

    def get_avatar_color(self, user_name: str):
        palette = [
            ft.Colors.AMBER, ft.Colors.BLUE, ft.Colors.BROWN, ft.Colors.CYAN,
            ft.Colors.GREEN, ft.Colors.INDIGO, ft.Colors.LIME, ft.Colors.ORANGE,
            ft.Colors.PINK, ft.Colors.PURPLE, ft.Colors.RED, ft.Colors.TEAL,
            ft.Colors.YELLOW
        ]
        return palette[hash(user_name) % len(palette)]


# -----------------------------
#   FILE HANDLING
# -----------------------------
def load_messages(room_id):
    filename = f"room_{room_id}.json"
    if os.path.exists(filename):
        with open(filename, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_message(room_id, msg_data):
    filename = f"room_{room_id}.json"
    msgs = load_messages(room_id)
    msgs.append(msg_data)
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(msgs, f, ensure_ascii=False, indent=2)



def load_private_messages(u1, u2):
    users = sorted([u1, u2])
    filename = f"private_{users[0]}_{users[1]}.json"
    if os.path.exists(filename):
        with open(filename, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_private_message(u1, u2, msg_data):
    users = sorted([u1, u2])
    filename = f"private_{users[0]}_{users[1]}.json"
    msgs = load_private_messages(u1, u2)
    msgs.append(msg_data)
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(msgs, f, ensure_ascii=False, indent=2)


# -----------------------------
#   MAIN
# -----------------------------
def main(page: ft.Page):
    page.title = "Flet Chat"
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
    page.vertical_alignment = ft.MainAxisAlignment.START

    # STATE
    current_room_id = None
    current_user_name = None
    current_recipient = None
    users_in_room = set()
    sidebar_visible = False

    # -----------------------------
    #   PRIVATE MESSAGE HANDLING
    # -----------------------------
    def select_user(user):
        nonlocal current_recipient

        # Clicar novamente → sair do privado
        if current_recipient == user:
            print(f"🔓 Privado com {user} terminado.")
            current_recipient = None
            new_message.hint_text = "Write a message..."
        else:
            print(f"🔒 Entrou em privado com {user}")
            current_recipient = user
            new_message.hint_text = f"Mensagem privada para {user}..."

        page.update()

    # -----------------------------
    #   SIDEBAR (USER LIST)
    # -----------------------------
    def toggle_sidebar():
        nonlocal sidebar_visible
        sidebar_visible = not sidebar_visible
        user_sidebar.visible = sidebar_visible

        if sidebar_visible:
            messages = load_messages(current_room_id)

            users_in_room.clear()
            for msg in messages:
                users_in_room.add(msg["user_name"])
            users_in_room.add(current_user_name)

            user_list.controls.clear()

            for user in sorted(users_in_room):

                bg = ft.Colors.BLUE_500 if current_recipient == user else ft.Colors.GREY_900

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
                                    color=ft.Colors.WHITE if current_recipient == user else ft.Colors.WHITE70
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

    # -----------------------------
    #   JOIN CHAT HANDLING
    # -----------------------------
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

        welcome_dlg.open = False
        new_message.prefix = ft.Text(f"{current_user_name}: ")

        header_room_text.value = f"Sala: {current_room_id}"
        header.visible = True
        back_to_login_btn.visible = True
        private_msg_btn.visible = True

        load_room_messages()
        page.update()

    # -----------------------------
    #   SEND MESSAGE
    # -----------------------------
    async def send_message_click(e):
        if new_message.value == "" or current_room_id is None:
            return

        # PRIVADO
        if current_recipient:
            page.pubsub.send_all(
                Message(
                    current_user_name,
                    new_message.value,
                    "private_message",
                    current_room_id,
                    recipient=current_recipient,
                )
            )
        else:
            # NORMAL
            page.pubsub.send_all(
                Message(
                    current_user_name,
                    new_message.value,
                    "chat_message",
                    current_room_id,
                )
            )

        new_message.value = ""
        await new_message.focus()

    # -----------------------------
    #   EXIT TO LOGIN
    # -----------------------------
    def go_back_to_login(e):
        chat.controls.clear()
        welcome_dlg.open = True
        page.update()

    # -----------------------------
    #   RECEIVE MESSAGE
    # -----------------------------
    def on_message(message: Message):

        if message.message_type == "chat_message":
            if message.room_id != current_room_id:
                return
            widget = ChatMessage(message)

        elif message.message_type == "private_message":
            if message.recipient != current_user_name and message.user_name != current_user_name:
                return
            widget = ChatMessage(message)
            widget.controls[1].controls.append(
                ft.Text("🔒 Mensagem Privada", size=10, color=ft.Colors.GREY_600)
            )

        elif message.message_type == "login_message":
            widget = ft.Text(message.text, italic=True, color=ft.Colors.BLACK_45, size=12)

        chat.controls.append(widget)
        page.update()

        # SAVE
        if message.message_type == "chat_message":
            save_message(current_room_id, message.__dict__)
        elif message.message_type == "private_message":
            save_private_message(message.user_name, message.recipient, message.__dict__)

    page.pubsub.subscribe(on_message)

    # -----------------------------
    #   LOGIN DIALOG
    # -----------------------------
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

    # -----------------------------
    #   CHAT AREA
    # -----------------------------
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

    send_button = ft.IconButton(
        icon=ft.Icons.SEND_ROUNDED,
        tooltip="Send",
        on_click=send_message_click,
    )

    # -----------------------------
    #   HEADER
    # -----------------------------
    back_to_login_btn = ft.IconButton(
        icon=ft.Icons.LOGOUT, visible=False, on_click=go_back_to_login
    )

    private_msg_btn = ft.IconButton(
        icon=ft.Icons.PERSON,
        tooltip="Users",
        visible=False,
        on_click=toggle_sidebar,
    )

    header_room_text = ft.Text("Sala: Geral", weight=ft.FontWeight.BOLD)

    header = ft.Container(
        content=ft.Row(
            [
                header_room_text,
                ft.Container(expand=True),
                private_msg_btn,
                back_to_login_btn,
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN
        ),
        padding=10,
        bgcolor=ft.Colors.GREY_800,
        border_radius=5,
        visible=False,
    )

    # -----------------------------
    #   SIDEBAR USERS
    # -----------------------------
    user_list = ft.Column([], spacing=10, expand=True)

    user_sidebar = ft.Container(
        content=user_list,
        width=150,
        padding=10,
        bgcolor=ft.Colors.GREY_900,
        border_radius=5,
        visible=False,
    )

    # -----------------------------
    #   FINAL LAYOUT
    # -----------------------------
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

    # -----------------------------
    #   LOAD ROOM MESSAGES
    # -----------------------------
    def load_room_messages():
        if not current_room_id:
            return

        chat.controls.clear()
        msgs = load_messages(current_room_id)

        for msg in msgs:
            message_obj = Message(**msg)
            chat.controls.append(ChatMessage(message_obj))

        page.update()

    welcome_dlg.on_close = lambda e: load_room_messages()


ft.run(main, host="0.0.0.0", port=8550)