
import flet as ft
from assistant_app.interfaces.gui.theme import IRON_CYAN, IRON_BG, BG_GRADIENT, IRON_WARNING, IRON_CYAN_DIM
from assistant_app.interfaces.gui.components.nav_rail import NavRail
from assistant_app.interfaces.gui.components.chat_window import ChatWindow
from assistant_app.interfaces.gui.components.voice_visualizer import VoiceVisualizer
from assistant_app.interfaces.gui.components.status_widget import StatusWidget

# Import Voice Logic (mocked or real)
try:
    from assistant_app.services.voice_command import process_voice_command
except ImportError:
    process_voice_command = None

def main(page: ft.Page) -> None:
    """
    Main entry point for the Electron GUI application.
    Sets up the theme, layout, and background tasks.
    """
    # === Page Configuration ===
    page.title = "JARVIS // PROTOCOL 7 (PATCHED)"
    page.bgcolor = IRON_BG
    page.padding = 0
    page.theme_mode = ft.ThemeMode.DARK
    
    # Window Properties
    page.window.width = 1200
    page.window.height = 800
    
    # Theme Configuration
    # We disable Material 3 to avoid the default surface tinting on dark backgrounds
    page.theme = ft.Theme(
        use_material3=False,
        color_scheme=ft.ColorScheme(
            primary=IRON_CYAN,
            surface="#000000",
            on_surface=IRON_CYAN,
            surface_tint=ft.Colors.TRANSPARENT,
        )
    )

    # === Components ===
    nav_rail = NavRail(on_change=lambda index: print(f"Nav: {index}"))
    
    chat_window = ChatWindow()
    chat_window.add_message("user", "Initialize protocol 7.")
    chat_window.add_message("jarvis", "Protocol 7 initiated. Systems online.")
    
    visualizer = VoiceVisualizer()
    status_widget = StatusWidget()
    
    # === Mic Button Logic ===
    is_listening = False
    
    # Define UI elements first so they can be referenced in toggle_mic
    mic_icon = ft.Icon("mic", size=40, color=IRON_CYAN)
    mic_label = ft.Text("IDLE", size=10, color=IRON_CYAN, weight=ft.FontWeight.BOLD)
    
    mic_btn_container = ft.Container(
        content=ft.Column([
            mic_icon,
            mic_label
        ], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=2),
        padding=10,
        border=ft.border.all(1, IRON_CYAN_DIM),
        border_radius=4,
        bgcolor=IRON_BG,
    )

    def toggle_mic(e):
        """Toggles the microphone state and updates UI visuals."""
        nonlocal is_listening
        is_listening = not is_listening
        
        # Update Visuals
        active_color = IRON_WARNING if is_listening else IRON_CYAN
        border_color = active_color
        
        mic_btn_container.shadow = ft.BoxShadow(spread_radius=10, blur_radius=30, color=IRON_CYAN) if is_listening else None
        mic_btn_container.border = ft.border.all(2, border_color)
        mic_icon.color = active_color
        mic_label.value = "LISTENING" if is_listening else "IDLE"
        mic_label.color = active_color
        
        # Update Visualizer State
        visualizer.set_state(is_listening)
        page.update()

    # Bind click event - using Container directly as button
    # Note: Flet Containers don't have on_click by default unless ink is used or wrapped. 
    # Wrapping in GestureDetector or InkWell is better practice, but for now we follow existing pattern if it worked
    # actually previous code didn't assign on_click to anything? 
    # Wait, the previous code defined `toggle_mic` but NEVER ASSIGNED IT. 
    # This feature was likely broken. I will fix it.
    mic_btn_container.on_click = toggle_mic 

    # === Layout Assembly ===
    
    # Center Column (Chat + Visualizer + Mic)
    center_content = ft.Column(
        [
            ft.Container(height=20, bgcolor=ft.Colors.TRANSPARENT), # Top Margin
            ft.Container(chat_window, height=350, bgcolor=ft.Colors.TRANSPARENT), 
            ft.Container(height=20, bgcolor=ft.Colors.TRANSPARENT),
            ft.Container(visualizer, height=100, bgcolor=ft.Colors.TRANSPARENT),
            ft.Container(height=30, bgcolor=ft.Colors.TRANSPARENT),
            ft.Row([mic_btn_container], alignment=ft.MainAxisAlignment.CENTER),
        ],
        spacing=0,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER
    )

    # Main Grid Structure
    layout = ft.Row(
        [
            nav_rail,
            ft.Container(width=40, bgcolor=ft.Colors.TRANSPARENT), # Spacer
            ft.Container(center_content, expand=True, bgcolor=ft.Colors.TRANSPARENT),
            ft.Container(width=40, bgcolor=ft.Colors.TRANSPARENT), # Right Margin
        ],
        expand=True
    )
    
    # Layered Stack for Background + Foreground + Overlays
    final_stack = ft.Stack(
        [
            # Layer 0: Background
             ft.Container(
                gradient=BG_GRADIENT,
                expand=True,
            ),
            
            # Layer 1: Main UI
            ft.Container(layout, padding=20, bgcolor=ft.Colors.TRANSPARENT),
            
            # Layer 2: Floating Widgets
            ft.Container(status_widget, bottom=20, right=20, bgcolor=ft.Colors.TRANSPARENT),
        ],
        expand=True
    )

    page.add(final_stack)
    
    # Start background tasks
    # Ensure these are non-blocking async tasks if visualizer.animate_loop is async
    page.run_task(visualizer.animate_loop)
    page.run_task(status_widget.update_stats)

ft.app(main)
