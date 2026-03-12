from dataclasses import dataclass
import os
import json
import flet as ft


@dataclass
class Message:
    user_name: str
    text: str
    message_type: str
    room_id: str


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
        if user_name:
            return user_name[:1].capitalize()
        else:
            return "Unknown"

    def get_avatar_color(self, user_name: str):
        colors_lookup = [
            ft.Colors.AMBER, ft.Colors.BLUE, ft.Colors.BROWN, ft.Colors.CYAN,
            ft.Colors.GREEN, ft.Colors.INDIGO, ft.Colors.LIME, ft.Colors.ORANGE,
            ft.Colors.PINK, ft.Colors.PURPLE, ft.Colors.RED, ft.Colors.TEAL,
            ft.Colors.YELLOW,
        ]
        return colors_lookup[hash(user_name) % len(colors_lookup)]


def load_messages(room_id):
    filename = f"room_{room_id}.json"
    if os.path.exists(filename):
        with open(filename, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_message(room_id, msg_data):
    filename = f"room_{room_id}.json"
    messages = load_messages(room_id)
    messages.append(msg_data)
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(messages, f, ensure_ascii=False, indent=2)


def main(page: ft.Page):
    page.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
    page.title = "Flet Chat"

    current_room_id = None
    current_user_name = None

    def join_chat_click(e):
        nonlocal current_room_id, current_user_name
        if not join_user_name.value:
            join_user_name.error_text = "Name cannot be blank!"
            join_user_name.update()
        elif not join_room_name.value:
            join_room_name.error_text = "Room name cannot be blank!"
            join_room_name.update()
        else:
            page.session.store.set("user_name", join_user_name.value)
            page.session.store.set("room_id", join_room_name.value)
            current_user_name = join_user_name.value
            current_room_id = join_room_name.value
            welcome_dlg.open = False
            new_message.prefix = ft.Text(f"{current_user_name}: ")
            page.pubsub.send_all(
                Message(
                    user_name=current_user_name,
                    text=f"{current_user_name} has joined the chat.",
                    message_type="login_message",
                    room_id=current_room_id,
                )
            )
            header_room_text.value = f"Sala: {current_room_id}"
            header_room_text.update()
            header.visible = True
            back_to_login_btn.visible = True
            load_room_messages()
            page.update()

    async def send_message_click(e):
        if new_message.value != "" and current_room_id:
            page.pubsub.send_all(
                Message(
                    current_user_name,
                    new_message.value,
                    message_type="chat_message",
                    room_id=current_room_id,
                )
            )
            new_message.value = ""
            await new_message.focus()

    def go_back_to_login(e):
        chat.controls.clear()
        welcome_dlg.open = True
        page.update()

    def on_message(message: Message):
        if message.room_id != current_room_id:
            return

        if message.message_type == "chat_message":
            m = ChatMessage(message)
        elif message.message_type == "login_message":
            m = ft.Text(message.text, italic=True, color=ft.Colors.BLACK_45, size=12)
        
        chat.controls.append(m)
        page.update()

        save_message(current_room_id, {
            "user_name": message.user_name,
            "text": message.text,
            "message_type": message.message_type,
            "room_id": message.room_id,
        })

    page.pubsub.subscribe(on_message)

    join_user_name = ft.TextField(
        label="Enter your name to join the chat",
        autofocus=True,
        on_submit=join_chat_click,
    )
    join_room_name = ft.TextField(
        label="Enter room name",
        hint_text="Ex: Sala Geral",
        on_submit=join_chat_click,
    )

    welcome_dlg = ft.AlertDialog(
        open=True,
        modal=True,
        title=ft.Text("Welcome!"),
        content=ft.Column([join_user_name, join_room_name], width=300, height=100, tight=True),
        actions=[ft.Button(content="Join chat", on_click=join_chat_click)],
        actions_alignment=ft.MainAxisAlignment.END,
    )

    page.overlay.append(welcome_dlg)

    chat = ft.ListView(
        expand=True,
        spacing=10,
        auto_scroll=True,
    )

    new_message = ft.TextField(
        hint_text="Write a message...",
        autofocus=True,
        shift_enter=True,
        min_lines=1,
        max_lines=5,
        filled=True,
        expand=True,
        on_submit=send_message_click,
    )

    back_to_login_btn = ft.IconButton(
        icon=ft.Icons.LOGOUT,
        tooltip="Voltar ao Login",
        visible=False,
        on_click=go_back_to_login,
    )

    header_room_text = ft.Text("Sala: Geral", weight=ft.FontWeight.BOLD)

    header = ft.Container(
        content=ft.Row([
            header_room_text,
            ft.Container(expand=True),
            back_to_login_btn,
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        padding=10,
        bgcolor=ft.Colors.GREY_100,
        border_radius=5,
        visible=False,
    )

    page.add(
        header,
        ft.Container(
            content=chat,
            border=ft.Border.all(1, ft.Colors.OUTLINE),
            border_radius=5,
            padding=10,
            expand=True,
        ),
        ft.Row(
            controls=[
                new_message,
                ft.IconButton(
                    icon=ft.Icons.SEND_ROUNDED,
                    tooltip="Send message",
                    on_click=send_message_click,
                ),
            ]
        ),
    )

    def load_room_messages():
        if current_room_id:
            chat.controls.clear()
            messages = load_messages(current_room_id)
            print(f"🚪 Entraste na sala: {current_room_id}")
            print(f"📂 Mensagens carregadas: {len(messages)}")
            for msg_data in messages:
                msg = Message(
                    user_name=msg_data["user_name"],
                    text=msg_data["text"],
                    message_type=msg_data["message_type"],
                    room_id=msg_data["room_id"],
                )
                if msg.message_type == "chat_message":
                    m = ChatMessage(msg)
                elif msg.message_type == "login_message":
                    m = ft.Text(msg.text, italic=True, color=ft.Colors.BLACK_45, size=12)
                chat.controls.append(m)
            page.update()

    def check_dialog_close(e):
        if not welcome_dlg.open:
            load_room_messages()
            page.update()

    welcome_dlg.on_close = check_dialog_close


ft.run(main, host="0.0.0.0", port=8550)