def lock_tabs_for_inference(self):
    """Disable the **entire** navigation bar while an inspection is running."""
    try:
        for btn_text, btn in self.nav_buttons.items():
            if btn and btn.winfo_exists():
                btn.config(state="disabled", bg="#ff6b6b", fg="#ffffff")
                print(f"🔒 Locked {btn_text} tab (Inspection active)")
    except Exception as e:
        print(f"Error locking tabs for inference: {e}") 