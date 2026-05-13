"""
Email Sender — Flet Desktop/Web App
UI flow: Login screen → Compose screen → Send result
Talks to the FastAPI backend via HTTP.
"""

import flet as ft
import httpx
import threading

API_BASE = "http://127.0.0.1:8000"   # Change if backend runs elsewhere


# ─────────────────────────────────────────────────────────────
# Shared state (simple; swap for a proper state manager at scale)
# ─────────────────────────────────────────────────────────────
class AppState:
    token: str | None = None
    user_email: str | None = None


state = AppState()


# ─────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────
def api_post(path: str, data: dict, token: str | None = None) -> dict:
    """Synchronous HTTP POST helper (runs off the main thread)."""
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    resp = httpx.post(f"{API_BASE}{path}", data=data, headers=headers, timeout=15)
    resp.raise_for_status()
    return resp.json()


def api_post_json(path: str, json: dict, token: str | None = None) -> dict:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    resp = httpx.post(f"{API_BASE}{path}", json=json, headers=headers, timeout=15)
    resp.raise_for_status()
    return resp.json()


# ─────────────────────────────────────────────────────────────
# Screens
# ─────────────────────────────────────────────────────────────

def login_screen(page: ft.Page, on_success):
    """Login card — email + password → POST /auth/login."""
    email_field    = ft.TextField(label="Email", hint_text="user@example.com",
                                  width=340, border_color=ft.Colors.BLUE_400,
                                  prefix_icon=ft.Icons.EMAIL_OUTLINED)
    password_field = ft.TextField(label="Password", password=True, can_reveal_password=True,
                                  width=340, border_color=ft.Colors.BLUE_400,
                                  prefix_icon=ft.Icons.LOCK_OUTLINE)
    status_text    = ft.Text("", color=ft.Colors.RED_400, size=13)
    login_btn      = ft.ElevatedButton(
        "Sign in", width=340, height=44,
        style=ft.ButtonStyle(bgcolor=ft.Colors.BLUE_700,
                             color=ft.Colors.WHITE))

    def do_login(e):
        status_text.value = ""
        login_btn.disabled = True
        login_btn.text = "Signing in…"
        page.update()

        def run():
            try:
                result = api_post(
                    "/auth/login",
                    data={"username": email_field.value, "password": password_field.value},
                )
                state.token      = result["access_token"]
                state.user_email = email_field.value
                page.run_thread(on_success)
            except httpx.HTTPStatusError as exc:
                detail = exc.response.json().get("detail", "Login failed")
                page.run_thread(lambda: setattr(status_text, "value", detail) or page.update())
            except Exception as exc:
                page.run_thread(lambda: setattr(status_text, "value", str(exc)) or page.update())
            finally:
                login_btn.disabled = False
                login_btn.text = "Sign in"
                page.run_thread(page.update)

        threading.Thread(target=run, daemon=True).start()

    login_btn.on_click = do_login

    return ft.Container(
        content=ft.Column(
            [
                ft.Icon(ft.Icons.MARK_EMAIL_READ, size=52, color=ft.Colors.BLUE_400),
                ft.Text("Email Sender", size=26, weight=ft.FontWeight.BOLD),
                ft.Text("Sign in to your account", size=14, color=ft.Colors.GREY_500),
                ft.Divider(height=16, color="transparent"),
                email_field,
                password_field,
                status_text,
                ft.Divider(height=8, color="transparent"),
                login_btn,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=12,
        ),
        padding=40,
        border_radius=16,
        bgcolor=ft.Colors.SURFACE,
        shadow=ft.BoxShadow(blur_radius=24, color=ft.Colors.with_opacity(0.12, ft.Colors.BLACK)),
        width=420,
    )


def compose_screen(page: ft.Page, on_logout):
    """Compose email card — fills in To/Subject/Body → POST /email/send."""
    to_field      = ft.TextField(label="To", hint_text="recipient@example.com",
                                 width=460, prefix_icon=ft.Icons.PERSON_OUTLINE)
    subject_field = ft.TextField(label="Subject", hint_text="Hello there…", width=460)
    body_field    = ft.TextField(label="Message body", multiline=True, min_lines=6,
                                 max_lines=12, width=460)
    html_check    = ft.Checkbox(label="Send as HTML", value=False)
    status_text   = ft.Text("", size=13)
    send_btn      = ft.ElevatedButton(
        "Send email", width=460, height=44,
        icon=ft.Icons.SEND,
        style=ft.ButtonStyle(bgcolor=ft.Colors.BLUE_700, color=ft.Colors.WHITE))

    def do_send(e):
        status_text.value = ""
        status_text.color = ft.Colors.GREY_600
        send_btn.disabled = True
        send_btn.text = "Sending…"
        page.update()

        def run():
            try:
                result = api_post_json(
                    "/email/send",
                    json={
                        "to": to_field.value,
                        "subject": subject_field.value,
                        "body": body_field.value,
                        "is_html": html_check.value,
                    },
                    token=state.token,
                )
                msg   = result.get("message", "Sent!")
                color = ft.Colors.GREEN_600

                def update_success():
                    status_text.value = f"✓ {msg}"
                    status_text.color = color
                    to_field.value = subject_field.value = body_field.value = ""
                    page.update()

                page.run_thread(update_success)
            except httpx.HTTPStatusError as exc:
                detail = exc.response.json().get("detail", "Send failed")
                def update_err():
                    status_text.value = f"✗ {detail}"
                    status_text.color = ft.Colors.RED_500
                    page.update()
                page.run_thread(update_err)
            except Exception as exc:
                def update_exc():
                    status_text.value = str(exc)
                    status_text.color = ft.Colors.RED_500
                    page.update()
                page.run_thread(update_exc)
            finally:
                send_btn.disabled = False
                send_btn.text = "Send email"
                page.run_thread(page.update)

        threading.Thread(target=run, daemon=True).start()

    send_btn.on_click = do_send

    header = ft.Row(
        [
            ft.Icon(ft.Icons.MARK_EMAIL_READ, size=28, color=ft.Colors.BLUE_400),
            ft.Text("Compose", size=22, weight=ft.FontWeight.BOLD, expand=True),
            ft.Text(state.user_email or "", size=12, color=ft.Colors.GREY_500),
            ft.IconButton(icon=ft.Icons.LOGOUT, tooltip="Sign out", on_click=lambda e: on_logout()),
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
    )

    return ft.Container(
        content=ft.Column(
            [
                header,
                ft.Divider(),
                to_field,
                subject_field,
                body_field,
                html_check,
                status_text,
                send_btn,
            ],
            spacing=12,
        ),
        padding=32,
        border_radius=16,
        bgcolor=ft.Colors.SURFACE,
        shadow=ft.BoxShadow(blur_radius=24, color=ft.Colors.with_opacity(0.12, ft.Colors.BLACK)),
        width=520,
    )


# ─────────────────────────────────────────────────────────────
# Main entry point
# ─────────────────────────────────────────────────────────────
def main(page: ft.Page):
    page.title       = "Email Sender"
    page.theme_mode  = ft.ThemeMode.LIGHT
    page.bgcolor     = ft.Colors.BLUE_GREY_50
    page.vertical_alignment   = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.padding     = 40

    def show_login():
        page.controls.clear()
        page.add(login_screen(page, on_success=show_compose))
        page.update()

    def show_compose():
        page.controls.clear()
        page.add(compose_screen(page, on_logout=show_login))
        page.update()

    show_login()


if __name__ == "__main__":
    ft.app(target=main)
